import unittest

from parsers.cpp_parser import parse_cpp
from cfg.cfg_builder import build_cfg
from analyses.pointer_analysis import (
    analyze_pointer_analysis,
    analyze_program_pointer_parameters
)


class TestPointerAnalysis(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.results = {}

        sample_files = [
            "test_pointer_analysis.cpp",
            "test_pointer_copy.cpp",
            "test_pointer_branches.cpp",
            "test_pointer_branch_two_targets.cpp",
            "test_pointer_null.cpp"
        ]

        for filename in sample_files:
            path = f"samples/cpp/{filename}"

            program = parse_cpp(path)
            function = program.functions[0]
            cfg = build_cfg(function)

            result = analyze_pointer_analysis(
                cfg,
                function.parameters
            )

            cls.results[filename] = (cfg, result)

    def find_node(self, cfg, code):
        for node in cfg.nodes:
            if node.statement and node.statement.code == code:
                return node.id

        self.fail(f"Node not found: {code}")

    def test_address_assignment(self):
        cfg, result = self.results["test_pointer_analysis.cpp"]

        node_id = self.find_node(cfg, "int* p = &x;")

        self.assertEqual(
            result.out_sets[node_id]["p"],
            {"x"}
        )

    def test_strong_update_replaces_old_target(self):
        cfg, result = self.results["test_pointer_analysis.cpp"]

        node_id = self.find_node(cfg, "p = &y")

        self.assertEqual(
            result.out_sets[node_id]["p"],
            {"y"}
        )

        self.assertNotIn(
            "x",
            result.out_sets[node_id]["p"]
        )

    def test_pointer_copy(self):
        cfg, result = self.results["test_pointer_copy.cpp"]

        node_id = self.find_node(cfg, "p = q")

        self.assertEqual(
            result.in_sets[node_id]["q"],
            {"y"}
        )

        self.assertEqual(
            result.out_sets[node_id]["p"],
            {"y"}
        )

    def test_branch_merges_possible_targets(self):
        cfg, result = self.results["test_pointer_branches.cpp"]

        node_id = self.find_node(cfg, "int z = *p;")

        self.assertEqual(
            result.in_sets[node_id]["p"],
            {"x", "y"}
        )

    def test_if_else_merges_both_targets(self):
        cfg, result = self.results[
            "test_pointer_branch_two_targets.cpp"
        ]

        node_id = self.find_node(cfg, "int result = *p;")

        self.assertEqual(
            result.in_sets[node_id]["p"],
            {"y", "z"}
        )

    def test_null_assignment_clears_points_to_set(self):
        cfg, result = self.results["test_pointer_null.cpp"]

        node_id = self.find_node(cfg, "p = nullptr")

        self.assertEqual(
            result.in_sets[node_id]["p"],
            {"x"}
        )

        self.assertEqual(
            result.out_sets[node_id]["p"],
            set()
        )

    def test_pointer_parameter_propagation(self):
        program = parse_cpp(
            "samples/cpp/test_pointer_parameters.cpp"
        )

        results = analyze_program_pointer_parameters(program)

        update_result = results["update"]
        main_result = results["main"]

        update_cfg = build_cfg(
            next(
                function for function in program.functions
                if function.name == "update"
            )
        )

        node_id = self.find_node(update_cfg, "p = nullptr")

        self.assertEqual(
            update_result.in_sets[node_id]["p"],
            {"x"}
        )

        self.assertEqual(
            update_result.out_sets[node_id]["p"],
            set()
        )

        self.assertTrue(
            any(
                "x" in state.get("ptr", set())
                for state in main_result.out_sets.values()
            )
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
