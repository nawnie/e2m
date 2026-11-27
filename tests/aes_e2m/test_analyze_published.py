"""Data-validity and accounting checks for the published-record analysis."""
from copy import deepcopy
from pathlib import Path
import unittest

from research.aes_e2m.analyze_published import (
    DataError, SOURCE_PATHS, analyze_audit, analyze_documents, analyze_repository,
    analyze_recheck, analyze_training, load_json,
)

ROOT = Path(__file__).resolve().parents[2]


class PublishedAnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = {name: load_json((ROOT / path).read_bytes()) for name, path in SOURCE_PATHS.items()}

    def test_published_regression_and_separate_task_denominator(self):
        report = analyze_repository(ROOT)
        self.assertFalse(report["candidate_programs_executed"])
        self.assertTrue(report["all_sources_match_upstream_control"])
        self.assertEqual(report["audit"]["all_records"]["candidate_goal_records"], 61)
        self.assertEqual(report["audit"]["all_records"]["unique_tasks"], 50)
        self.assertEqual(report["audit"]["failures"]["candidate_goal_records"], 16)
        survivors = report["audit"]["survivors"]
        self.assertEqual(survivors["candidate_goal_records"], 45)
        self.assertEqual(survivors["full_valid_comparison_budget_records"], 26)
        self.assertEqual(survivors["fewer_valid_comparisons_than_requested_records"], 19)
        self.assertEqual(survivors["min_valid_comparisons"], 4304)
        self.assertEqual(survivors["reference_valid_comparisons_total"], 219546)
        self.assertEqual(survivors["reference_skipped_total"], 5454)
        self.assertEqual(survivors["full_attempt_budget_records"], 45)
        self.assertEqual(survivors["short_attempt_budget_records"], 0)
        self.assertEqual(report["recheck"]["candidate_goal_records"], 64)
        self.assertEqual(report["recheck"]["accepted_records"], 61)
        self.assertEqual(report["recheck"]["accepted_min_valid_comparisons"], 3276)
        self.assertIsNone(report["recheck"]["attempted_total"])
        self.assertIsNone(report["recheck"]["reference_skipped_total"])
        self.assertEqual(report["training"]["elapsed_s_reported"], 10699)
        self.assertEqual(report["training"]["optimizer_steps_reported"], 1260)
        self.assertEqual(report["training"]["eval_loss_entries"], 0)

    def test_json_rejects_duplicate_keys_and_nonfinite_numbers(self):
        for raw in (b'{"rows":{},"rows":{}}', b'{"seconds":NaN}', b'{"seconds":Infinity}', b'[]'):
            with self.subTest(raw=raw), self.assertRaises(DataError):
                load_json(raw)

    def test_duplicate_candidate_goal_is_not_double_counted(self):
        data = deepcopy(self.inputs["audit"])
        data["rows"].append(deepcopy(data["rows"][0]))
        data["checked"] += 1
        data["failed"] += 1
        with self.assertRaisesRegex(DataError, "duplicate audit"):
            analyze_audit(data)

    def test_invalid_audit_counts_and_types_are_rejected(self):
        for field, value in (("v2_cases", -1), ("v2_cases", True), ("v2_cases", 5001),
                             ("v2_skipped", 5000), ("v2_ok", "false"), ("goal", "unknown")):
            data = deepcopy(self.inputs["audit"])
            data["rows"][0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(DataError):
                analyze_audit(data)

    def test_header_counts_are_cross_checked(self):
        for field in ("checked", "failed"):
            data = deepcopy(self.inputs["audit"])
            data[field] += 1
            with self.subTest(field=field), self.assertRaises(DataError):
                analyze_audit(data)

    def test_audit_must_cover_exactly_the_accepted_recheck_set(self):
        inputs = deepcopy(self.inputs)
        inputs["audit"]["rows"][0]["task_id"] = "other_task"
        with self.assertRaisesRegex(DataError, "identities"):
            analyze_documents(**inputs)

    def test_skipped_cases_are_not_misreported_as_early_termination(self):
        row = {"src": "search", "task_id": "fixture", "goal": "size", "v2_ok": True,
               "tests_pass": True, "v2_cases": 3, "v2_skipped": 2, "detail": ""}
        summary, _ = analyze_audit({"n": 5, "families": "v2", "checked": 1, "failed": 0, "rows": [row]})
        self.assertEqual(summary["survivors"]["full_attempt_budget_records"], 1)
        self.assertEqual(summary["survivors"]["full_valid_comparison_budget_records"], 0)
        row["v2_skipped"] = 1
        summary, _ = analyze_audit({"n": 5, "families": "v2", "checked": 1, "failed": 0, "rows": [row]})
        self.assertEqual(summary["survivors"]["short_attempt_budget_records"], 1)

    def test_recheck_missing_counts_remain_unknown_only_for_failed_records(self):
        data = {"n": 5, "seconds": 0, "rows": {"search|fixture|size": {
            "accepted": False, "stage": "compile", "diff_cases": None}}}
        summary, _ = analyze_recheck(data)
        self.assertEqual(summary["records_with_unknown_valid_comparisons"], 1)
        self.assertIsNone(summary["attempted_total"])
        data["rows"]["search|fixture|size"]["accepted"] = True
        with self.assertRaisesRegex(DataError, "accepted recheck"):
            analyze_recheck(data)

    def test_training_invalid_denominators_and_nonfinite_values(self):
        for field, value in (("global_steps", 0), ("global_steps", True),
                             ("elapsed_s", float("inf")), ("train_examples", 1)):
            data = deepcopy(self.inputs["training"])
            data[field] = value
            with self.subTest(field=field), self.assertRaises(DataError):
                analyze_training(data)


if __name__ == "__main__":
    unittest.main()
