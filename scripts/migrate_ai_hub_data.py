#!/usr/bin/env python3
"""One-way, guarded copy of AI HUB account data from Render PostgreSQL to Supabase.

Required environment:
  DATABASE_URL          source Render PostgreSQL URL (read-only use)
  SUPABASE_DATABASE_URL  destination Supabase PostgreSQL URL

Only the six AI HUB public tables are copied. The MFQ schema is never touched.
The destination must be empty in all six tables; otherwise the script aborts.
"""
from __future__ import annotations

import os
import sys
from collections import OrderedDict

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

TABLES = (
    "users",
    "account_sessions",
    "conversations",
    "messages",
    "user_preferences",
    "usage_events",
)
BATCH_SIZE = 500


def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def connect(url: str, *, readonly: bool = False):
    # Never log connection strings or credentials.
    conn = psycopg.connect(url, sslmode="require", row_factory=dict_row)
    if readonly:
        conn.execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY")
    return conn


def table_columns(conn, table: str) -> list[str]:
    rows = conn.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = %s
        ORDER BY ordinal_position
        """,
        (table,),
    ).fetchall()
    return [row["column_name"] for row in rows]


def row_count(conn, table: str) -> int:
    return conn.execute(
        sql.SQL("SELECT count(*) AS n FROM {}.{}").format(
            sql.Identifier("public"), sql.Identifier(table)
        )
    ).fetchone()["n"]


def copy_table(source, target, table: str) -> tuple[int, int]:
    source_columns = table_columns(source, table)
    target_columns = table_columns(target, table)
    if not source_columns:
        print(f"{table}: source table absent; skipped")
        return 0, 0
    if not target_columns:
        raise RuntimeError(f"Destination table public.{table} does not exist")
    if source_columns != target_columns:
        raise RuntimeError(
            f"Column mismatch in public.{table}; source={source_columns}, "
            f"destination={target_columns}"
        )

    before = row_count(source, table)
    if before == 0:
        print(f"{table}: 0 rows")
        return 0, 0

    select_query = sql.SQL("SELECT {} FROM {}.{} ORDER BY 1").format(
        sql.SQL(", ").join(map(sql.Identifier, source_columns)),
        sql.Identifier("public"),
        sql.Identifier(table),
    )
    insert_query = sql.SQL("INSERT INTO {}.{} ({}) VALUES ({})").format(
        sql.Identifier("public"),
        sql.Identifier(table),
        sql.SQL(", ").join(map(sql.Identifier, target_columns)),
        sql.SQL(", ").join(sql.Placeholder() for _ in target_columns),
    )

    copied = 0
    with source.cursor() as read_cursor:
        read_cursor.execute(select_query)
        while True:
            batch = read_cursor.fetchmany(BATCH_SIZE)
            if not batch:
                break
            values = [tuple(row[column] for column in source_columns) for row in batch]
            target.cursor().executemany(insert_query, values)
            copied += len(values)

    after = row_count(target, table)
    if after != before or copied != before:
        raise RuntimeError(
            f"Count mismatch in public.{table}: source={before}, "
            f"copied={copied}, destination={after}"
        )
    print(f"{table}: copied and verified {copied} rows")
    return before, after


def main() -> int:
    source_url = required_env("DATABASE_URL")
    target_url = required_env("SUPABASE_DATABASE_URL")

    with connect(source_url, readonly=True) as source, connect(target_url) as target:
        with source.transaction():
            source.execute(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
            )
            source_counts = OrderedDict(
                (table, row_count(source, table) if table_columns(source, table) else 0)
                for table in TABLES
            )
            print("Source inventory:", dict(source_counts))

        with target.transaction():
            target_counts = {
                table: row_count(target, table) for table in TABLES
            }
            if any(target_counts.values()):
                raise RuntimeError(
                    "Destination is not empty; refusing to overwrite or merge. "
                    f"Existing destination counts: {target_counts}"
                )

            verified = {}
            for table in TABLES:
                copied, destination_count = copy_table(source, target, table)
                verified[table] = {
                    "source": copied,
                    "destination": destination_count,
                }

            final_counts = {
                table: row_count(target, table) for table in TABLES
            }
            for table in TABLES:
                if final_counts[table] != source_counts[table]:
                    raise RuntimeError(
                        f"Final verification failed for {table}: "
                        f"source={source_counts[table]}, "
                        f"destination={final_counts[table]}"
                    )

        print("MIGRATION_SUCCESS")
        print("Final verified counts:", final_counts)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        # Exception messages are controlled and must not contain credentials.
        print(f"MIGRATION_FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)
