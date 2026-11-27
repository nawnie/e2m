"""Behavioral regressions for incomplete evidence and real emulator controls."""
import pytest

from e2m.harness.diff import DiffResult
from research.aes_e2m.deadline_demo import run_demo
from research.aes_e2m.verification import VerificationProfile, assess_result


def profile(**changes):
    values = dict(name="test", families="v2", attempts=100, min_valid=100)
    values.update(changes)
    return VerificationProfile(**values)


def test_real_emulator_deadline_and_skip_controls():
    result = run_demo()
    assert result["ok"], result["checks"]
    rejected = result["observations"]["real_clock_wrong_candidate"]
    assert rejected["upstream"]["counterexample"]["args"] == [1]


def test_completed_attempts_with_reference_skips_do_not_meet_strict_valid_budget():
    r = assess_result(DiffResult(True, n_cases=60, n_skipped=40), profile())
    assert r["attempt_budget_complete"] is True
    assert r["verdict"] == "inconclusive"
    assert r["reason"] == "valid_comparison_budget_incomplete"


def test_explicit_valid_threshold_allows_skips_without_hiding_them():
    r = assess_result(DiffResult(True, n_cases=60, n_skipped=40), profile(min_valid=60))
    assert r["verdict"] == "pass_bounded"
    assert r["reference_skipped"] == 40


def test_counterexample_rejects_even_when_budget_is_incomplete():
    r = assess_result(DiffResult(False, n_cases=1, counterexample={"args": [1]}), profile())
    assert r["verdict"] == "rejected"
    assert r["attempt_budget_complete"] is False


def test_failed_reference_is_inconclusive_but_invalid_candidate_is_rejected():
    reference = DiffResult(False, detail="reference does not assemble: invalid")
    candidate = DiffResult(False, detail="candidate does not assemble: invalid")
    assert assess_result(reference, profile())["verdict"] == "inconclusive"
    assert assess_result(candidate, profile())["verdict"] == "rejected"


@pytest.mark.parametrize("change", [
    {"families": "v3"}, {"attempts": 0}, {"min_valid": 101},
    {"min_valid": 0}, {"attempts": True}, {"instruction_limit": 0},
    {"time_budget_s": float("nan")}, {"case_timeout_s": -1.0},
])
def test_invalid_profiles_fail_before_execution(change):
    with pytest.raises(ValueError):
        profile(**change)


@pytest.mark.parametrize("r", [
    DiffResult(True, n_cases=-1), DiffResult(True, n_cases=101),
    DiffResult(True, n_cases=60, n_skipped=50), DiffResult(True, n_cases=True),
])
def test_invalid_receipt_counters_are_not_accepted(r):
    with pytest.raises(ValueError):
        assess_result(r, profile())
