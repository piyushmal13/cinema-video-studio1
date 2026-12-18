import tempfile
import unittest
from pathlib import Path

from scripts.agent_system import (
    AgentCoordinator,
    DEPARTMENTS,
    QC_DEPARTMENTS,
    build_department_plan,
    detect_production_mode,
    evidence_preflight,
)


class AgentSystemTests(unittest.TestCase):
    def test_registry_has_unique_named_departments(self):
        self.assertEqual(len(DEPARTMENTS), 44)
        self.assertEqual(len({item.key for item in DEPARTMENTS}), 44)

    def test_qc_team_keys_exist_in_the_registry(self):
        keys = {item.key for item in DEPARTMENTS}
        self.assertEqual(len(QC_DEPARTMENTS), 6)
        self.assertTrue(set(QC_DEPARTMENTS) <= keys)

    def test_production_modes_are_selected_from_the_brief(self):
        self.assertEqual(detect_production_mode("Today's forex market update"), "market_update")
        self.assertEqual(detect_production_mode("Make a TradeBook product campaign"), "product_campaign")
        self.assertEqual(detect_production_mode("Gold Trading Day 1 beginner lesson"), "education_series")
        self.assertEqual(detect_production_mode("A fantasy short film"), "original_film")

    def test_research_librarian_is_active_by_default_and_can_be_disabled(self):
        import os
        from unittest.mock import patch

        with patch.dict(os.environ, {"CINEMA_INTELLIGENCE_ENABLED": "1"}):
            enabled = build_department_plan("Create an original short film")
        with patch.dict(os.environ, {"CINEMA_INTELLIGENCE_ENABLED": "0"}):
            disabled = build_department_plan("Create an original short film")
        enabled_status = {item["key"]: item["status"] for item in enabled["departments"]}
        disabled_status = {item["key"]: item["status"] for item in disabled["departments"]}
        self.assertEqual(enabled_status["research_librarian"], "planned")
        self.assertEqual(disabled_status["research_librarian"], "not_configured")

    def test_research_agents_form_a_three_step_pipeline(self):
        plan = build_department_plan("Create an original short film")
        by_key = {item["key"]: item for item in plan["departments"]}
        for key in ("research_methodologist", "deep_research_analyst", "research_synthesizer"):
            self.assertEqual(by_key[key]["status"], "planned")
        self.assertEqual(by_key["deep_research_analyst"]["dependencies"], ["research_methodologist"])
        self.assertEqual(by_key["research_synthesizer"]["dependencies"], ["deep_research_analyst"])

    def test_optional_platform_capabilities_are_not_claimed_as_available(self):
        plan = build_department_plan("Make a general short film")
        by_key = {item["key"]: item for item in plan["departments"]}
        self.assertEqual(by_key["social_intelligence"]["status"], "not_configured")
        self.assertEqual(by_key["performance_analyst"]["status"], "not_configured")

    def test_coordinator_records_success_and_failure_without_swallowing_errors(self):
        plan = build_department_plan("Create a general short film")
        coordinator = AgentCoordinator("job-123", plan)
        result = coordinator.run("executive_producer", lambda: {"format": "vertical"})
        self.assertEqual(result, {"format": "vertical"})
        with self.assertRaisesRegex(ValueError, "bad input"):
            coordinator.run("audience_psychologist", lambda: (_ for _ in ()).throw(ValueError("bad input")))
        manifest = coordinator.manifest()
        self.assertEqual(manifest["summary"]["completed"], 1)
        self.assertEqual(manifest["summary"]["failed"], 1)
        self.assertEqual(manifest["execution"][1]["error_type"], "ValueError")

    def test_manifest_counts_unique_specialists_separately_from_repeated_tasks(self):
        plan = build_department_plan("Create a general short film")
        coordinator = AgentCoordinator("job-counts", plan)
        coordinator.run("executive_producer", lambda: "brief pass one")
        coordinator.run("executive_producer", lambda: "brief pass two")
        manifest = coordinator.manifest()
        self.assertEqual(manifest["summary"]["completed"], 1)
        self.assertEqual(manifest["summary"]["completed_invocations"], 2)
        producer = next(item for item in manifest["departments"] if item["key"] == "executive_producer")
        self.assertEqual(producer["status"], "completed")
        self.assertEqual(manifest["summary"]["unique_departments_total"], 44)

    def test_dependencies_must_complete_before_downstream_agent_runs(self):
        plan = build_department_plan("Create a short film")
        coordinator = AgentCoordinator("job-deps", plan)
        with self.assertRaisesRegex(RuntimeError, "dependencies"):
            coordinator.run("story_architect", lambda: "should not run")
        coordinator.run("executive_producer", lambda: "brief accepted")
        coordinator.run("story_architect", lambda: "story shape")
        coordinator.run("subject_fact_checker", lambda: "evidence preflight")
        self.assertEqual(coordinator.run("scriptwriter", lambda: "script"), "script")

    def test_evidence_preflight_never_claims_truth_validation(self):
        report = evidence_preflight(
            "Gold rose 2.5% today",
            "Source: https://example.com/market/gold",
        )
        self.assertEqual(report["review_type"], "evidence_preflight")
        self.assertEqual(report["source_urls_seen"], 1)
        self.assertEqual(report["specific_numeric_claims_in_brief"], 1)
        self.assertIn("require_primary_source_validation", report["decision"])

    def test_manifest_is_written_atomically(self):
        plan = build_department_plan("Create a general short film")
        coordinator = AgentCoordinator("job-456", plan)
        coordinator.run("executive_producer", lambda: "ok")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "out" / "agents.json"
            coordinator.write(path)
            self.assertTrue(path.is_file())
            self.assertFalse(path.with_suffix(".json.tmp").exists())


if __name__ == "__main__":
    unittest.main()
