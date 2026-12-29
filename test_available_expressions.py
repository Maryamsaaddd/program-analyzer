import unittest

from parsers.cpp_parser import parse_cpp
from cfg.cfg_builder import build_cfg
from analyses.available_expressions import analyze_available_expressions


class TestAvailableExpressions(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        program = parse_cpp(
            "samples/cpp/test_available_expressions.cpp"
        )

        function = program.functions[0]
        cls.cfg = build_cfg(function)
        cls.result = analyze_available_expressions(cls.cfg)

    def find_node(self, code):
        for node in self.cfg.nodes:
            if node.statement and node.statement.code == code:
                return node.id

        self.fail(f"Node not found: {code}")

    def test_first_expression_is_generated(self):
        node_id = self.find_node("int a = x + y;")

        self.assertIn(
            "x + y",
            self.result.gen[node_id]
        )

    def test_expression_is_available_before_second_assignment(self):
        node_id = self.find_node("int b = x + y;")

        self.assertIn(
            "x + y",
            self.result.in_sets[node_id]
        )

    def test_reassignment_kills_expression(self):
        node_id = self.find_node("x = 30")

        self.assertIn(
            "x + y",
            self.result.kill[node_id]
        )

        self.assertNotIn(
            "x + y",
            self.result.out_sets[node_id]
        )

    def test_expression_is_not_available_after_reassignment(self):
        node_id = self.find_node("int c = x + y;")

        self.assertNotIn(
            "x + y",
            self.result.in_sets[node_id]
        )

    def test_expression_is_generated_again_after_recomputation(self):
        node_id = self.find_node("int c = x + y;")

        self.assertIn(
            "x + y",
            self.result.gen[node_id]
        )

        self.assertIn(
            "x + y",
            self.result.out_sets[node_id]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
