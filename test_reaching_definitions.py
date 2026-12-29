import unittest

from parsers.cpp_parser import parse_cpp
from cfg.cfg_builder import build_cfg
from analyses.reaching_definitions import analyze_reaching_definitions


class TestReachingDefinitions(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        program = parse_cpp(
            "samples/cpp/test_reaching_definitions.cpp"
        )

        function = program.functions[0]
        cls.cfg = build_cfg(function)
        cls.result = analyze_reaching_definitions(cls.cfg)

    def find_node(self, code):
        for node in self.cfg.nodes:
            if node.statement and node.statement.code == code:
                return node.id

        self.fail(f"Node not found: {code}")

    def test_original_definition_is_generated(self):
        node_id = self.find_node("int x = 10;")

        self.assertEqual(
            self.result.gen[node_id],
            {f"D{node_id}_x"}
        )

    def test_conditional_definition_is_generated(self):
        node_id = self.find_node("x = 20")

        self.assertEqual(
            self.result.gen[node_id],
            {f"D{node_id}_x"}
        )

    def test_redefinition_kills_previous_definition(self):
        original_node = self.find_node("int x = 10;")
        assignment_node = self.find_node("x = 20")

        self.assertIn(
            f"D{original_node}_x",
            self.result.kill[assignment_node]
        )

    def test_both_definitions_reach_merge_point(self):
        original_node = self.find_node("int x = 10;")
        assignment_node = self.find_node("x = 20")
        merge_node = self.find_node("int y = x + 5;")

        expected_definitions = {
            f"D{original_node}_x",
            f"D{assignment_node}_x"
        }

        self.assertTrue(
            expected_definitions.issubset(
                self.result.in_sets[merge_node]
            )
        )

    def test_new_definition_reaches_assignment_output(self):
        assignment_node = self.find_node("x = 20")

        self.assertIn(
            f"D{assignment_node}_x",
            self.result.out_sets[assignment_node]
        )

        original_node = self.find_node("int x = 10;")

        self.assertNotIn(
            f"D{original_node}_x",
            self.result.out_sets[assignment_node]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
