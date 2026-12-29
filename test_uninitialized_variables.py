import unittest

from parsers.cpp_parser import parse_cpp
from cfg.cfg_builder import build_cfg
from analyses.uninitialized_variables import analyze_uninitialized_variables


def analyze_function(file_path, function_name="main"):
    program = parse_cpp(file_path)

    function = next(
        function
        for function in program.functions
        if function.name == function_name
    )

    return analyze_uninitialized_variables(
        build_cfg(function),
        function.parameters
    )


class TestUninitializedVariables(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.basic_result = analyze_function(
            "samples/cpp/test_uninitialized.cpp"
        )

        cls.parameter_result = analyze_function(
            "samples/cpp/test_uninitialized_control.cpp",
            "initialized_parameter"
        )

        cls.both_branches_result = analyze_function(
            "samples/cpp/test_uninitialized_control.cpp",
            "both_branches"
        )

        cls.one_branch_result = analyze_function(
            "samples/cpp/test_uninitialized_control.cpp",
            "one_branch"
        )

        cls.assigned_result = analyze_function(
            "samples/cpp/test_uninitialized_control.cpp",
            "assigned_before_use"
        )

        cls.loop_result = analyze_function(
            "samples/cpp/test_uninitialized_control.cpp",
            "loop_initialization"
        )

    def test_detects_uninitialized_variable_in_expression(self):
        findings = self.basic_result.findings

        self.assertIn(
            ("x", 6),
            {(f.variable, f.line) for f in findings}
        )

    def test_detects_uninitialized_variable_in_return(self):
        findings = self.basic_result.findings

        self.assertIn(
            ("a", 14),
            {(f.variable, f.line) for f in findings}
        )

    def test_detects_variable_not_initialized_on_all_paths(self):
        findings = self.basic_result.findings

        self.assertIn(
            ("x", 14),
            {(f.variable, f.line) for f in findings}
        )

    def test_basic_sample_finding_count(self):
        self.assertEqual(len(self.basic_result.findings), 3)

    def test_parameters_are_initialized(self):
        self.assertEqual(len(self.parameter_result.findings), 0)

    def test_both_branches_initialize_variable(self):
        self.assertEqual(len(self.both_branches_result.findings), 0)

    def test_one_branch_does_not_initialize_variable(self):
        self.assertEqual(len(self.one_branch_result.findings), 1)
        self.assertEqual(
            self.one_branch_result.findings[0].variable,
            "x"
        )

    def test_assignment_before_use_is_valid(self):
        self.assertEqual(len(self.assigned_result.findings), 0)

    def test_loop_may_not_execute(self):
        self.assertEqual(len(self.loop_result.findings), 1)
        self.assertEqual(
            self.loop_result.findings[0].variable,
            "x"
        )

    def test_result_serialization(self):
        data = self.basic_result.to_dict()

        self.assertIn("findings", data)
        self.assertIn("initialized_in", data)
        self.assertIn("initialized_out", data)
        self.assertEqual(data["finding_count"], 3)

    def test_finding_contains_source_information(self):
        finding = self.basic_result.findings[0]

        self.assertTrue(finding.function_name)
        self.assertTrue(finding.variable)
        self.assertGreater(finding.line, 0)
        self.assertTrue(finding.statement)
        self.assertTrue(finding.message)


if __name__ == "__main__":
    unittest.main(verbosity=2)
