import unittest

from parsers.cpp_parser import parse_cpp
from cfg.cfg_builder import build_cfg
from analyses.dead_code import analyze_dead_code


def analyze_function(file_path, function_name="main"):
    program = parse_cpp(file_path)

    function = next(
        function
        for function in program.functions
        if function.name == function_name
    )

    return analyze_dead_code(build_cfg(function))


class TestDeadCode(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.result = analyze_function(
            "samples/cpp/test_dead_code.cpp"
        )

        cls.control_result = analyze_function(
            "samples/cpp/test_dead_code_control.cpp"
        )

        cls.increment_result = analyze_function(
            "samples/cpp/test_dead_increment.cpp"
        )

        cls.decrement_result = analyze_function(
            "samples/cpp/test_dead_decrement.cpp"
        )

    def test_detects_overwritten_assignment(self):
        x_findings = [
            finding for finding in self.result.findings
            if finding.variable == "x"
        ]
        self.assertEqual(len(x_findings), 2)

    def test_detects_unused_variable(self):
        variables = {
            finding.variable for finding in self.result.findings
        }
        self.assertIn("unused", variables)

    def test_does_not_report_used_variables(self):
        variables = {
            finding.variable for finding in self.result.findings
        }
        self.assertNotIn("y", variables)
        self.assertNotIn("z", variables)

    def test_does_not_report_function_call_assignment(self):
        variables = {
            finding.variable for finding in self.result.findings
        }
        self.assertNotIn("result", variables)

    def test_reports_correct_lines(self):
        lines = {
            finding.line for finding in self.result.findings
        }
        self.assertEqual(lines, {6, 7, 9})

    def test_result_serialization(self):
        data = self.result.to_dict()
        self.assertIn("findings", data)
        self.assertIn("dead_store_count", data)
        self.assertEqual(data["dead_store_count"], 3)

    def test_detects_dead_assignments_in_branches(self):
        dead_x_lines = {
            finding.line for finding in self.control_result.findings
            if finding.variable == "x"
        }
        self.assertEqual(dead_x_lines, {5, 7})

    def test_preserves_initial_assignment_used_in_condition(self):
        lines = {
            finding.line for finding in self.control_result.findings
        }
        self.assertNotIn(2, lines)

    def test_does_not_report_live_loop_assignments(self):
        variables = {
            finding.variable for finding in self.control_result.findings
        }
        self.assertNotIn("y", variables)

    def test_detects_unused_variable_after_loop(self):
        variables = {
            finding.variable for finding in self.control_result.findings
        }
        self.assertIn("unused", variables)

    def test_control_flow_finding_lines(self):
        lines = {
            finding.line for finding in self.control_result.findings
        }
        self.assertEqual(lines, {5, 7, 16})

    def test_detects_unused_builtin_increment(self):
        findings = [
            finding for finding in self.increment_result.findings
            if finding.statement == "b++"
        ]
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].variable, "b")

    def test_does_not_report_volatile_increment(self):
        statements = {
            finding.statement for finding in self.increment_result.findings
        }
        self.assertNotIn("v++", statements)

    def test_does_not_report_overloaded_increment(self):
        statements = {
            finding.statement for finding in self.increment_result.findings
        }
        self.assertNotIn("c++", statements)

    def test_detects_postfix_and_prefix_decrements(self):
        statements = {
            finding.statement for finding in self.decrement_result.findings
        }
        self.assertEqual(statements, {"a--", "--b", "c--"})

    def test_decrement_findings_have_correct_variables(self):
        variables = {
            finding.variable for finding in self.decrement_result.findings
        }
        self.assertEqual(variables, {"a", "b", "c"})

    def test_decrement_findings_have_correct_lines(self):
        lines = {
            finding.line for finding in self.decrement_result.findings
        }
        self.assertEqual(lines, {3, 6, 9})


if __name__ == "__main__":
    unittest.main(verbosity=2)
