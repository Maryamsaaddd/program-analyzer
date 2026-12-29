import unittest

from parsers.cpp_parser import parse_cpp
from cfg.cfg_builder import build_cfg
from analyses.redundant_definitions import (
    analyze_redundant_definitions
)


class TestRedundantDefinitions(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        program = parse_cpp(
            "samples/cpp/test_redundant_definitions.cpp"
        )

        function = next(
            function
            for function in program.functions
            if function.name == "main"
        )

        cls.result = analyze_redundant_definitions(
            build_cfg(function)
        )

    def test_detects_overwritten_definitions(self):
        self.assertEqual(
            self.result.overwritten_count,
            3
        )

    def test_reports_correct_variables(self):
        variables = [
            finding.variable
            for finding in self.result.findings
        ]

        self.assertEqual(
            variables,
            ["x", "a", "a"]
        )

    def test_reports_correct_source_lines(self):
        lines = {
            finding.line
            for finding in self.result.findings
        }

        self.assertEqual(lines, {2, 6, 7})

    def test_identifies_replacement_definition(self):
        x_finding = next(
            finding
            for finding in self.result.findings
            if finding.variable == "x"
        )

        self.assertEqual(
            x_finding.overwritten_by[0]["line"],
            3
        )

    def test_does_not_report_last_assignment(self):
        lines = {
            finding.line
            for finding in self.result.findings
        }

        self.assertNotIn(8, lines)

    def test_does_not_report_definition_used_in_condition(self):
        lines = {
            finding.line
            for finding in self.result.findings
        }

        self.assertNotIn(10, lines)

    def test_does_not_report_independent_branch_assignments(self):
        lines = {
            finding.line
            for finding in self.result.findings
        }

        self.assertNotIn(12, lines)
        self.assertNotIn(14, lines)

    def test_result_serialization(self):
        data = self.result.to_dict()

        self.assertEqual(data["overwritten_count"], 3)
        self.assertEqual(len(data["findings"]), 3)

        self.assertIn(
            "overwritten_by",
            data["findings"][0]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
