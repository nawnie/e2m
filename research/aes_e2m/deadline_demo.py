"""Real-emulator mechanism checks, with explicitly injected deadline in one arm.

Run: python -m research.aes_e2m.deadline_demo --output results/.../deadline.json
This is a designed diagnostic, not a representative candidate benchmark.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import e2m.harness.diff as upstream_diff
from e2m.harness.tasks import Task, TestCase
from research.aes_e2m.verification import VerificationProfile, check

UPSTREAM_COMMIT = "e41b43e602b21331789afb9b8ed19a7d1f6fe3ce"
REFERENCE = bytes.fromhex("4889f8c3")  # mov rax,rdi; ret
WRONG = bytes.fromhex("31c0c3")  # xor eax,eax; ret
# test rdi,rdi; jne invalid; xor eax,eax; ret; invalid: ud2
PARTIAL_REFERENCE = bytes.fromhex("4885ff750331c0c30f0b")


def run_demo() -> dict:
    task = Task(
        id="aes_deadline_diagnostic", spec="Return the signed 64-bit input.",
        signature="int64_t f(int64_t x)",
        reference_c="int64_t f(int64_t x) { return x; }",
        tests=[TestCase(args=[0], expected_return=0) for _ in range(60)]
        + [TestCase(args=[1], expected_return=1) for _ in range(40)],
    )
    profile = VerificationProfile(
        name="aes-diagnostic-v2-strict-100", families="v2", attempts=100,
        min_valid=100, seed=0, instruction_limit=100, time_budget_s=1.0,
    )
    # One clock read starts the budget and 60 allow inputs. The next reads 2s.
    # Replace this module's clock object only, not Python's global time module.
    ticks = iter([0.0] * 61 + [2.0])
    with patch.object(upstream_diff, "time", SimpleNamespace(monotonic=lambda: next(ticks))):
        interrupted = check(task, WRONG, REFERENCE, profile)
    # A generous real budget avoids tying the diagnostic to machine speed.
    complete_profile = VerificationProfile(
        name="aes-diagnostic-v2-strict-100-real-clock", families="v2",
        attempts=100, min_valid=100, seed=0, instruction_limit=100,
        time_budget_s=30.0,
    )
    full_wrong = check(task, WRONG, REFERENCE, complete_profile)
    full_correct = check(task, REFERENCE, REFERENCE, complete_profile)
    reference_skips = check(task, WRONG, PARTIAL_REFERENCE, complete_profile)
    observations = {
        "injected_deadline_wrong_candidate": interrupted,
        "real_clock_wrong_candidate": full_wrong,
        "real_clock_correct_candidate": full_correct,
        "real_clock_reference_skips": reference_skips,
    }
    checks = {
        "interrupted_upstream_accepts_60": interrupted["upstream"]["ok"] and interrupted["attempted"] == 60,
        "interrupted_aes_inconclusive": interrupted["verdict"] == "inconclusive",
        "complete_run_finds_mismatch_at_61": full_wrong["verdict"] == "rejected" and full_wrong["attempted"] == 61,
        "identity_control_completes_100": full_correct["verdict"] == "pass_bounded" and full_correct["attempted"] == 100,
        "reference_skip_arm_consumes_100": reference_skips["attempted"] == 100 and reference_skips["reference_skipped"] == 40,
        "reference_skip_arm_is_inconclusive": reference_skips["upstream"]["ok"] and reference_skips["verdict"] == "inconclusive",
    }
    corpus = [t.args for t in task.tests]
    corpus_bytes = json.dumps(corpus, separators=(",", ":")).encode()
    return {
        "schema_version": 1,
        "experiment": "AES-E2M-003 mechanism diagnostic, phase 0",
        "baseline_commit": UPSTREAM_COMMIT,
        "backend": "unicorn",
        "evidence_class": "executed_diagnostic_with_injected_deadline_in_one_arm",
        "fixture": {
            "signature": task.signature, "inputs": corpus,
            "input_sha256": hashlib.sha256(corpus_bytes).hexdigest(),
            "reference_hex": REFERENCE.hex(), "wrong_candidate_hex": WRONG.hex(),
            "partial_reference_hex": PARTIAL_REFERENCE.hex(),
            "reference_sha256": hashlib.sha256(REFERENCE).hexdigest(),
            "wrong_candidate_sha256": hashlib.sha256(WRONG).hexdigest(),
            "partial_reference_sha256": hashlib.sha256(PARTIAL_REFERENCE).hexdigest(),
        },
        "observations": observations,
        "checks": checks,
        "ok": all(checks.values()),
        "limitations": [
            "The first arm injects clock readings; it is not a natural timeout rate or a speed measurement.",
            "All inputs are designed original tests, so v2 mutation-family quality is not evaluated.",
            "This isolates diff_check. Round 7's earlier full fixed-test gate would reject this particular fixture before differential checking; no end-to-end Round 7 bypass is demonstrated.",
            "The partial reference intentionally fails for x=1; those inputs do not establish a candidate mismatch.",
            "The adapter changes verdict accounting only, not the upstream execution or generation policy.",
            "No Kairo model, adaptive policy, held-out efficacy study, or training run was executed.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run_demo()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "ok": result["ok"], "checks": result["checks"]}))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
