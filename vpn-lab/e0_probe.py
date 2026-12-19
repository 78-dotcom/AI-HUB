#!/usr/bin/env python3
"""E0 capability probe for an ephemeral GitHub-hosted Ubuntu runner.

Creates only temporary network objects inside the disposable runner and removes
them in a finally block. It does not change repository services or external hosts.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import time
import uuid
from pathlib import Path

OUT = Path("vpn-lab/e0-report.json")
results: list[dict] = []
created_ns: str | None = None
created_links = False
created_tun = False
v0 = "e0v0"
v1 = "e0v1"
tun_name = "e0tun"


def record(name: str, ok: bool, detail: str = "", required: bool = True) -> None:
    results.append({
        "check": name,
        "status": "PASS" if ok else ("FAIL" if required else "WARN"),
        "required": required,
        "detail": detail[-1500:],
    })


def run(args: list[str], timeout: int = 15) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, timeout=timeout, check=False)


def probe(name: str, args: list[str], required: bool = True) -> bool:
    if shutil.which(args[0]) is None:
        record(name, False, f"Command not found: {args[0]}", required)
        return False
    try:
        p = run(args)
        record(name, p.returncode == 0, f"exit={p.returncode}\n{p.stdout}", required)
        return p.returncode == 0
    except Exception as exc:
        record(name, False, repr(exc), required)
        return False


def main() -> int:
    global created_ns, created_links, created_tun

    meta = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "kernel": platform.release(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "is_root": (os.geteuid() == 0),
        "virtualization": "unknown",
        "meminfo": {},
    }

    try:
        p = run(["systemd-detect-virt"], timeout=5) if shutil.which("systemd-detect-virt") else None
        if p:
            meta["virtualization"] = p.stdout.strip() or "none/unknown"
        if Path("/proc/meminfo").exists():
            for line in Path("/proc/meminfo").read_text().splitlines():
                if line.startswith(("MemTotal:", "MemAvailable:")):
                    k, v = line.split(":", 1)
                    meta["meminfo"][k] = v.strip()

        record("root_privileges", meta["is_root"], f"euid={os.geteuid()}")
        record("iproute2_available", shutil.which("ip") is not None, shutil.which("ip") or "")
        tun_path = Path("/dev/net/tun")
        record("tun_device_node", tun_path.exists(), f"exists={tun_path.exists()}")

        # Create/delete a temporary network namespace.
        ns = "e0-" + uuid.uuid4().hex[:8]
        p = run(["ip", "netns", "add", ns])
        if p.returncode == 0:
            created_ns = ns
            q = run(["ip", "netns", "delete", ns])
            created_ns = None if q.returncode == 0 else ns
            record("network_namespace_create_delete", q.returncode == 0,
                   f"create=0; delete={q.returncode}; {q.stdout}")
        else:
            record("network_namespace_create_delete", False, p.stdout)

        # Create/delete a temporary TUN interface.
        p = run(["ip", "tuntap", "add", "dev", tun_name, "mode", "tun"])
        if p.returncode == 0:
            created_tun = True
            q = run(["ip", "tuntap", "del", "dev", tun_name, "mode", "tun"])
            created_tun = q.returncode != 0
            record("tun_interface_create_delete", q.returncode == 0,
                   f"create=0; delete={q.returncode}; {q.stdout}")
        else:
            record("tun_interface_create_delete", False, p.stdout)

        # A temporary veth pair is used to test netem without altering lo/eth0.
        p = run(["ip", "link", "add", v0, "type", "veth", "peer", "name", v1])
        if p.returncode == 0:
            created_links = True
            record("veth_pair_create", True, p.stdout)
            q = run(["tc", "qdisc", "add", "dev", v0, "root", "netem", "delay", "10ms"])
            record("tc_netem_add", q.returncode == 0, f"exit={q.returncode}\n{q.stdout}")
            if q.returncode == 0:
                d = run(["tc", "qdisc", "del", "dev", v0, "root"])
                record("tc_netem_delete", d.returncode == 0, f"exit={d.returncode}\n{d.stdout}")
            else:
                record("tc_netem_delete", False, "Skipped: netem was not added.")
        else:
            record("veth_pair_create", False, p.stdout)
            record("tc_netem_add", False, "Skipped: veth pair unavailable.")
            record("tc_netem_delete", False, "Skipped: veth pair unavailable.")

        # Read-only firewall visibility check; no rules are added or changed.
        probe("nft_read_ruleset", ["nft", "list", "ruleset"], required=False)

    except Exception as exc:
        record("probe_runtime", False, repr(exc))
    finally:
        if created_ns:
            run(["ip", "netns", "delete", created_ns])
        if created_tun:
            run(["ip", "tuntap", "del", "dev", tun_name, "mode", "tun"])
        if created_links:
            run(["ip", "link", "del", v0])

    required_failures = [x for x in results if x["required"] and x["status"] != "PASS"]
    report = {
        "experiment": "E0",
        "purpose": "Check whether the ephemeral GitHub-hosted Linux runner can support later isolated VPN lab tests.",
        "metadata": meta,
        "checks": results,
        "overall": "PASS" if not required_failures else "BLOCKED",
        "required_failures": [x["check"] for x in required_failures],
        "limitations": [
            "This is a capability probe, not evidence that a VPN tunnel or transport switch works.",
            "A hosted runner is ephemeral; this cannot establish 24h/72h soak stability.",
            "Results apply only to this runner image and execution; repeat before relying on them."
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if not required_failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
