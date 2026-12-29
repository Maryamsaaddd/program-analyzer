import unittest

from parsers.cpp_parser import parse_cpp
from cfg.cfg_builder import build_cfg
from analyses.null_dereference import analyze_null_dereferences


def analyze_file(path):
    program = parse_cpp(path)

    return {
        function.name: analyze_null_dereferences(
            build_cfg(function),
            function.parameters
        )
        for function in program.functions
    }


class TestNullDereference(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.basic = analyze_file(
            "samples/cpp/test_null_dereference.cpp"
        )

        cls.advanced = analyze_file(
            "samples/cpp/test_null_dereference_advanced.cpp"
        )

        cls.arrow = analyze_file(
            "samples/cpp/test_null_arrow.cpp"
        )

    def test_detects_definite_null_dereferences(self):
        findings = self.basic["main"].findings

        self.assertEqual(len(findings), 2)
        self.assertEqual(
            {finding.variable for finding in findings},
            {"p", "s"}
        )

        self.assertTrue(
            all(f.severity == "definite" for f in findings)
        )

    def test_reports_correct_source_lines(self):
        lines = {
            finding.line
            for finding in self.basic["main"].findings
        }

        self.assertEqual(lines, {5, 19})

    def test_does_not_report_non_null_pointer(self):
        variables = {
            finding.variable
            for finding in self.basic["main"].findings
        }

        self.assertNotIn("q", variables)

    def test_respects_null_check_true_branch(self):
        variables = {
            finding.variable
            for finding in self.basic["main"].findings
        }

        self.assertNotIn("r", variables)

    def test_pointer_variables_are_identified(self):
        self.assertEqual(
            self.basic["main"].pointer_variables,
            {"p", "q", "r", "s"}
        )

    def test_results_can_be_serialized(self):
        data = self.basic["main"].to_dict()

        self.assertIn("IN", data)
        self.assertIn("OUT", data)
        self.assertIn("findings", data)
        self.assertEqual(len(data["findings"]), 2)

    def test_unknown_pointer_parameter_is_possible(self):
        findings = self.advanced["test_parameter"].findings

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].variable, "p")
        self.assertEqual(findings[0].severity, "possible")

    def test_null_pointer_copy_is_detected(self):
        findings = self.advanced["main"].findings

        self.assertIn(
            "r",
            {finding.variable for finding in findings}
        )

    def test_null_check_false_branch_is_safe(self):
        findings = self.advanced["main"].findings

        self.assertNotIn(
            "s",
            {
                finding.variable
                for finding in findings
                if finding.severity == "possible"
            }
        )

    def test_non_null_reassignment_is_safe(self):
        findings = self.advanced["main"].findings

        self.assertNotIn(
            "t",
            {finding.variable for finding in findings}
        )

    def test_null_arrow_dereference_is_detected(self):
        findings = self.arrow["main"].findings

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].variable, "p")
        self.assertEqual(findings[0].severity, "definite")
        self.assertEqual(findings[0].line, 7)


if __name__ == "__main__":
    unittest.main(verbosity=2)
