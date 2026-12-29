import unittest

from parsers.cpp_parser import parse_cpp
from cfg.cfg_builder import build_cfg
from analyses.very_busy_expressions import analyze_very_busy_expressions


class TestVeryBusyExpressions(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        program = parse_cpp(
            "samples/cpp/test_very_busy_expressions.cpp"
        )

        function = program.functions[0]
        cls.cfg = build_cfg(function)
        cls.result = analyze_very_busy_expressions(cls.cfg)

    def find_node(self, code):
        for node in self.cfg.nodes:
            if node.statement and node.statement.code == code:
                return node.id

        self.fail(f"Node not found: {code}")

    def test_expression_is_generated_at_second_computation(self):
        node_id = self.find_node("int b = x + y;")

        self.assertIn(
            "x + y",
            self.result.gen[node_id]
        )

    def test_expression_is_very_busy_before_first_computation(self):
        node_id = self.find_node("int a = x + y;")

        self.assertIn(
            "x + y",
            self.result.in_sets[node_id]
        )

    def test_expression_remains_very_busy_after_first_computation(self):
        node_id = self.find_node("int a = x + y;")

        self.assertIn(
            "x + y",
            self.result.out_sets[node_id]
        )

    def test_modifying_operand_kills_expression(self):
        node_id = self.find_node("int y = 20;")

        self.assertIn(
            "x + y",
            self.result.kill[node_id]
        )

        self.assertNotIn(
            "x + y",
            self.result.in_sets[node_id]
        )

    def test_expression_is_not_very_busy_after_operand_modification(self):
        node_id = self.find_node("int x = 10;")

        self.assertNotIn(
            "x + y",
            self.result.out_sets[node_id]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
