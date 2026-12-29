import unittest

from parsers.java_parser import parse_java
from cfg.cfg_builder import build_cfg

from analyses.dead_code import analyze_dead_code
from analyses.redundant_definitions import analyze_redundant_definitions
from analyses.uninitialized_variables import analyze_uninitialized_variables


def analyze_java_function(file_path, function_name):
    program = parse_java(file_path)

    function = next(
        function
        for function in program.functions
        if function.name == function_name
    )

    cfg = build_cfg(function)

    return {
        "dead_code": analyze_dead_code(cfg),
        "redundant_definitions": analyze_redundant_definitions(cfg),
        "uninitialized": analyze_uninitialized_variables(
            cfg,
            function.parameters
        )
    }


class TestJavaDataflow(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        file_path = "samples/java/DataflowRegressionTest.java"

        cls.both_branches = analyze_java_function(
            file_path,
            "bothBranches"
        )

        cls.one_branch = analyze_java_function(
            file_path,
            "oneBranch"
        )

    def test_uninitialized_declaration_is_not_dead_code(self):
        self.assertEqual(
            len(self.both_branches["dead_code"].findings),
            0
        )

    def test_uninitialized_declaration_is_not_redundant(self):
        self.assertEqual(
            len(self.both_branches["redundant_definitions"].findings),
            0
        )

    def test_both_branches_initialize_variable(self):
        self.assertEqual(
            len(self.both_branches["uninitialized"].findings),
            0
        )

    def test_one_branch_initialization_is_not_dead_code(self):
        self.assertEqual(
            len(self.one_branch["dead_code"].findings),
            0
        )

    def test_one_branch_initialization_is_not_redundant(self):
        self.assertEqual(
            len(self.one_branch["redundant_definitions"].findings),
            0
        )

    def test_one_branch_detects_uninitialized_variable(self):
        findings = self.one_branch["uninitialized"].findings

        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].variable, "value")


if __name__ == "__main__":
    unittest.main(verbosity=2)
