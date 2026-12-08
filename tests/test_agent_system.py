import tempfile
import unittest
from pathlib import Path

from scripts.agent_system import (
    AgentCoordinator,
    DEPARTMENTS,
    build_department_plan,
    detect_production_mode,
)


class AgentSystemTests(unittest.TestCase):
    def test_registry_has_twenty_named_departments(self):
        self.assertEqual(len(DEPARTMENTS), 20)
        self.assertEqual(len({item.key for item in DEPARTMENTS}), 20)

    def test_production_modes_are_selected_from_the_brief(self):
        self.assertEqual(detect_production_mode("Today's forex market update"), "market_update")
        self.assertEqual(detect_production_mode("Make a TradeBook product campaign"), "product_campaign")
        self.assertEqual(detect_production_mode("Gold Trading Day 1 beginner lesson"), "education_series")
        self.assertEqual(detect_production_mode("A fantasy short film"), "original_film")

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
