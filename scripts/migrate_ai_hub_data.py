#!/usr/bin/env python3
"""One-time staged AI HUB transfer from Render PostgreSQL to Supabase RPC."""
from __future__ import annotations
import json, os, sys, uuid, urllib.error, urllib.request
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID
import psycopg
from psycopg.rows import dict_row
TABLES={
"users":("id",["id","email","password_hash","created_at"]),
"account_sessions":("token_hash",["token_hash","user_id","expires_at","created_at"]),
"conversations":("id",["id","user_id","title","selected_model","created_at","updated_at","archived_at"]),
"messages":("id",["id","conversation_id","role","content","provider_id","model_id","input_tokens","output_tokens","created_at"]),
"user_preferences":("user_id",["user_id","language","preferred_model","preferences_json","updated_at"]),
"usage_events":("id",["id","user_id","conversation_id","provider_id","model_id","input_tokens","output_tokens","estimated_cost_usd","request_status","created_at"]),
}
BATCH_SIZE=500
def required(n):
 v=os.getenv(n,"").strip()
 if not v: raise RuntimeError(f"Missing required environment variable: {n}")
 return v
def json_default(v):
 if isinstance(v,UUID): return str(v)
 if isinstance(v,(datetime,date)): return v.isoformat()
 if isinstance(v,Decimal): return str(v)
 raise TypeError(f"Unsupported value type: {type(v).__name__}")
def rpc(base,key,name,payload):
 req=urllib.request.Request(base.rstrip("/"),
  data=json.dumps(payload,default=json_default,separators=(",",":")).encode(),method="POST",
  headers={"apikey":key,"Authorization":"Bearer "+key,"x-migration-token":os.environ["MIGRATION_TOKEN"],"Content-Type":"application/json","Accept":"application/json"})
 try:
  with urllib.request.urlopen(req,timeout=60) as r:
   raw=r.read(); return json.loads(raw.decode()) if raw else None
 except urllib.error.HTTPError as e:
  raise RuntimeError(f"Supabase RPC {name} failed ({e.code}): {e.read(4096).decode('utf-8','replace')}") from None
 except urllib.error.URLError as e:
  raise RuntimeError(f"Supabase RPC {name} connection failed: {e.reason}") from None
def main():
 source_url=required("DATABASE_URL"); base=required("SUPABASE_FUNCTION_URL")
 key=required("SUPABASE_ANON_KEY"); token=required("MIGRATION_TOKEN")
 mid=str(uuid.uuid4())
 with psycopg.connect(source_url,sslmode="require",row_factory=dict_row,read_only=True,
                      isolation_level=psycopg.IsolationLevel.REPEATABLE_READ) as source:
  with source.transaction():
   counts={}
   for table,(_,expected) in TABLES.items():
    rows=source.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name=%s ORDER BY ordinal_position",(table,)).fetchall()
    actual=[r["column_name"] for r in rows]
    if actual!=expected: raise RuntimeError(f"Schema mismatch in public.{table}: {actual}")
    counts[table]=source.execute(f'SELECT count(*) AS n FROM public."{table}"').fetchone()["n"]
   if rpc(base,key,"begin",{"action":"begin","migration_id":mid,"expected_counts":counts}).get("ok") is not True:
    raise RuntimeError("Supabase did not confirm migration initialization")
   for table,(pk,cols) in TABLES.items():
    q='SELECT '+", ".join('"'+c+'"' for c in cols)+f' FROM public."{table}" ORDER BY "'+pk+'"'
    cur=source.cursor(); cur.execute(q); offset=0
    while True:
     batch=cur.fetchmany(BATCH_SIZE)
     if not batch: break
     rows=[dict(r) for r in batch]
     accepted=rpc(base,key,"stage",{"action":"stage","migration_id":mid,"table":table,"start_index":offset,"rows":rows})
     if accepted.get("accepted")!=len(rows): raise RuntimeError(f"Unexpected staged batch size for {table}")
     offset+=len(rows)
    cur.close()
    if offset!=counts[table]: raise RuntimeError(f"Source count mismatch for {table}")
    print(f"{table}: staged {offset} rows")
 committed=rpc(base,key,"commit",{"action":"commit","migration_id":mid})
 if committed.get("counts")!=counts: raise RuntimeError(f"Commit counts differ: {committed}")
 verified=rpc(base,key,"counts",{"action":"counts"})
 if verified.get("counts")!=counts: raise RuntimeError(f"Destination verification failed: {verified}")
 if rpc(base,key,"finish",{"action":"finish"}).get("ok") is not True:
  raise RuntimeError("Temporary authorization cleanup not confirmed")
 print("MIGRATION_SUCCESS"); print("Verified counts:",json.dumps(verified,sort_keys=True))
if __name__=="__main__":
 try: main()
 except Exception as e:
  print(f"MIGRATION_FAILED: {e}",file=sys.stderr); raise SystemExit(1)
