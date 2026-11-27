"""Capture public-safe environment and exact source identity for CPU receipts."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess

UPSTREAM_COMMIT = "e41b43e602b21331789afb9b8ed19a7d1f6fe3ce"
ROOT = Path(__file__).resolve().parents[2]


def command(argv: list[str]) -> dict:
    try:
        result = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, timeout=20)
        return {"exit_code": result.returncode, "stdout": result.stdout.strip(), "stderr": result.stderr.strip()}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"exit_code": None, "error_type": type(exc).__name__}


def capture() -> dict:
    tree = subprocess.run(
        ["git", "ls-tree", "-r", "-z", UPSTREAM_COMMIT], cwd=ROOT,
        capture_output=True, check=True,
    ).stdout
    changed, missing, count = [], [], 0
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        meta, raw_path = entry.split(b"\t", 1)
        _mode, kind, expected = meta.split()
        if kind != b"blob":
            continue
        count += 1
        path = raw_path.decode()
        try:
            raw = (ROOT / path).read_bytes()
        except FileNotFoundError:
            missing.append(path)
            continue
        actual = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        if actual != expected.decode():
            changed.append(path)
    packages = sorted(
        ({"name": d.metadata["Name"], "version": d.version} for d in importlib.metadata.distributions()),
        key=lambda d: d["name"].lower(),
    )
    cpu_model = None
    if Path("/proc/cpuinfo").is_file():
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    tools = {}
    for name in ("gcc", "as", "ld", "qemu-x86_64", "rustc", "git"):
        available = shutil.which(name) is not None
        output = command([name, "--version"]) if available else None
        tools[name] = {"available": available, "version_first_line":
                       output["stdout"].splitlines()[0] if output and output.get("stdout") else None}
    gpu = command([
        "nvidia-smi", "--query-gpu=name,memory.total,driver_version,power.limit",
        "--format=csv,noheader",
    ]) if shutil.which("nvidia-smi") else {"available": False, "reason": "nvidia-smi not found"}
    code_paths = sorted([*ROOT.glob("research/aes_e2m/*.py"), *ROOT.glob("tests/aes_e2m/*.py")])
    source_hashes = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in code_paths}
    inputs = ["tasks/starter.jsonl", "tasks/gcc-O2-cands.jsonl", "eval/heldout.jsonl",
              "eval/val_split.json", "tasks/scaled.jsonl", "data/scaled/sft_lora2.jsonl"]
    data = {p: {"present": (ROOT / p).is_file(), "sha256":
                hashlib.sha256((ROOT / p).read_bytes()).hexdigest() if (ROOT / p).is_file() else None}
            for p in inputs}
    cpu_max = Path("/sys/fs/cgroup/cpu.max")
    memory_max = Path("/sys/fs/cgroup/memory.max")
    return {
        "schema_version": 1,
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "upstream_commit": UPSTREAM_COMMIT,
        "checkout_head_at_capture": command(["git", "rev-parse", "HEAD"])["stdout"],
        "branch_at_capture": command(["git", "branch", "--show-current"])["stdout"],
        "upstream_source_check": {"tracked_blobs": count, "changed_paths": changed,
                                  "missing_paths": missing, "all_match": not changed and not missing},
        "research_source_sha256": source_hashes,
        "python": platform.python_version(),
        "os": {"system": platform.system(), "release": platform.release(), "machine": platform.machine()},
        "cpu": {"model": cpu_model, "logical_cpus_visible": os.cpu_count(),
                "affinity_cpus": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
                "cgroup_cpu_max": cpu_max.read_text().strip() if cpu_max.is_file() else None},
        "cgroup_memory_max": memory_max.read_text().strip() if memory_max.is_file() else None,
        "gpu": gpu,
        "tools": tools,
        "packages": packages,
        "inputs": data,
        "emulator_backend": os.environ.get("E2M_EMU_BACKEND", "unicorn"),
        "limitations": ["This describes the current process environment, not Jarvis or Sager.",
                        "A visible CPU count is not a reserved compute allocation.",
                        "No GPU training or remote connectivity is established by this receipt."],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = capture()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "upstream_source_check": result["upstream_source_check"]}))
    return 0 if result["upstream_source_check"]["all_match"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
