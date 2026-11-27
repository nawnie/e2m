"""Explicit bounded verdicts over the unchanged upstream differential checker.

This adapter does not strengthen input generation or prove equivalence. It
keeps incomplete work distinct from a completed, predeclared test budget.
"""
from __future__ import annotations

import math
import os
from dataclasses import asdict, dataclass
from typing import Any

from e2m.harness.assemble import Assembled
from e2m.harness.diff import DiffResult, diff_check
from e2m.harness.tasks import Task


@dataclass(frozen=True)
class VerificationProfile:
    name: str
    families: str
    attempts: int
    min_valid: int
    seed: int = 0
    instruction_limit: int = 100_000
    case_timeout_s: float = 0.3
    time_budget_s: float = 120.0

    def __post_init__(self) -> None:
        if not self.name.strip() or self.families not in {"v1", "v2"}:
            raise ValueError("a profile name and explicit v1/v2 family are required")
        for key in ("attempts", "min_valid", "seed", "instruction_limit"):
            if type(getattr(self, key)) is not int:
                raise ValueError(f"{key} must be an integer")
        if self.attempts < 10 or not 10 <= self.min_valid <= self.attempts:
            raise ValueError("require 10 <= min_valid <= attempts")
        if self.instruction_limit < 1:
            raise ValueError("instruction_limit must be positive")
        if any(not math.isfinite(v) or v <= 0 for v in (self.case_timeout_s, self.time_budget_s)):
            raise ValueError("timeouts must be finite and positive")


def assess_result(result: DiffResult, profile: VerificationProfile) -> dict[str, Any]:
    """Interpret one upstream result without rerunning or hiding its verdict.

    Upstream n_cases includes a failing candidate comparison: the reference
    executed successfully, even when the candidate crashed or disagreed.
    Skips mean reference failure, not evidence of candidate correctness.
    """
    if any(type(n) is not int or n < 0 for n in (result.n_cases, result.n_skipped)):
        raise ValueError("upstream counters must be nonnegative integers")
    attempted = result.n_cases + result.n_skipped
    if attempted > profile.attempts:
        raise ValueError("upstream counters exceed the declared attempt budget")
    complete = attempted == profile.attempts
    if result.counterexample is not None:
        verdict, reason = "rejected", "counterexample_or_candidate_execution_failure"
    elif result.detail.startswith("candidate does not assemble:"):
        verdict, reason = "rejected", "candidate_assembly_failure"
    elif not complete:
        verdict, reason = "inconclusive", "attempt_budget_incomplete"
    elif result.n_cases < profile.min_valid:
        verdict, reason = "inconclusive", "valid_comparison_budget_incomplete"
    elif not result.ok:
        verdict, reason = "inconclusive", "upstream_check_unsuccessful_without_counterexample"
    else:
        verdict, reason = "pass_bounded", "declared_budget_completed_without_counterexample"
    return {
        "schema_version": 1,
        "profile": asdict(profile),
        "verdict": verdict,
        "reason": reason,
        "attempted": attempted,
        "reference_valid_comparisons": result.n_cases,
        "reference_skipped": result.n_skipped,
        "attempt_budget_complete": complete,
        "upstream": asdict(result),
        "scope": "Finite generated-input evidence; not a proof of equivalence.",
    }


def check(
    task: Task,
    candidate: Assembled | str | bytes,
    reference: Assembled | str | bytes,
    profile: VerificationProfile,
) -> dict[str, Any]:
    """Run the pinned checker with explicit families, counts, and limits.

    The first research profile supports Unicorn only. An explicit reference
    instruction cap avoids hidden reference calibration calls. Upstream's
    time budget excludes assembly and input generation; it is not an
    end-to-end wall-clock cap. The candidate cap remains upstream's policy.
    """
    if os.environ.get("E2M_EMU_BACKEND", "unicorn").lower() != "unicorn":
        raise ValueError("this research profile requires E2M_EMU_BACKEND=unicorn")
    result = diff_check(
        task, candidate, reference,
        n=profile.attempts, seed=profile.seed,
        families=profile.families,
        insn_limit=profile.instruction_limit,
        timeout_s=profile.case_timeout_s,
        time_budget_s=profile.time_budget_s,
    )
    return assess_result(result, profile)
