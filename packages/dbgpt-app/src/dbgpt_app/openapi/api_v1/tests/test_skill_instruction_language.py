"""Check shipped instructions, while retaining source-language parser fixtures."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[7]
HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")


class SkillInstructionLanguageTest(unittest.TestCase):
    def test_entrypoints_have_no_untranslated_chinese_instructions(self):
        paths = list((ROOT / "skills").rglob("SKILL.md"))
        self.assertGreater(len(paths), 5)
        for path in paths:
            text = path.read_text(encoding="utf-8")
            # These are existing annotation protocol markers, not response-language rules.
            if path == ROOT / "skills/dashboard-builder/SKILL.md":
                for marker in ("修改组件", "指标解释", "异常分析"):
                    text = text.replace(marker, "")
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIsNone(HAN.search(text))
                self.assertRegex(text, r"(?m)^name: .+")
                self.assertRegex(text, r"(?m)^description: .+")

    def test_financial_references_and_templates_are_translated(self):
        root = ROOT / "skills/financial-report-analyzer"
        for folder in ("references", "templates"):
            for path in (root / folder).iterdir():
                if path.suffix in {".md", ".html"}:
                    with self.subTest(path=path.name):
                        self.assertIsNone(HAN.search(path.read_text(encoding="utf-8")))

    def test_financial_workflow_contract_survives_translation(self):
        root = ROOT / "skills/financial-report-analyzer"
        text = (root / "SKILL.md").read_text(encoding="utf-8")
        for token in (
            "prepare_financial_report", "save_financial_topic", "review_financial_report",
            "read_financial_report", "prepare_financial_comparison", "resolve_financial_comparison",
            "findingReferenceTemplates", "humanVerified", "unsupported", "pdfplumber>=0.10.4",
        ):
            self.assertIn(token, text)
        self.assertIn("user's language", text)
        html = (root / "templates/report_template.html").read_text(encoding="utf-8")
        for field in ("REVENUE", "ROE", "PROFITABILITY_ANALYSIS", "ADVANTAGES_LIST", "RISKS_LIST"):
            self.assertIn("{{" + field + "}}", html)

    def test_csv_does_not_instruct_a_chinese_default(self):
        text = (ROOT / "skills/csv-data-analysis/SKILL.md").read_text(encoding="utf-8")
        self.assertIn('Default to `"en"`', text)
        self.assertIn("Vietnamese", text)
        self.assertNotIn('Default to `"zh"`', text)


if __name__ == "__main__":
    unittest.main()
