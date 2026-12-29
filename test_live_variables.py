import unittest

from parsers.cpp_parser import parse_cpp
from cfg.cfg_builder import build_cfg
from analyses.live_variables import analyze_live_variables


class TestLiveVariables(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        program = parse_cpp(
            "samples/cpp/test_live_variables.cpp"
        )

        function = program.functions[0]
        cls.cfg = build_cfg(function)
        cls.result = analyze_live_variables(cls.cfg)

    def find_node(self, code):
        for node in self.cfg.nodes:
            if node.statement and node.statement.code == code:
                return node.id

        self.fail(f"Node not found: {code}")

    def test_expression_uses_x_and_y(self):
        node_id = self.find_node("int z = x + y;")

        self.assertEqual(
            self.result.use[node_id],
            {"x", "y"}
        )

    def test_declaration_defines_z(self):
        node_id = self.find_node("int z = x + y;")

        self.assertEqual(
            self.result.definitions[node_id],
            {"z"}
        )

    def test_x_and_y_are_live_before_expression(self):
        node_id = self.find_node("int z = x + y;")

        self.assertEqual(
            self.result.in_sets[node_id],
            {"x", "y"}
        )

    def test_only_z_is_live_after_expression(self):
        node_id = self.find_node("int z = x + y;")

        self.assertEqual(
            self.result.out_sets[node_id],
            {"z"}
        )

    def test_reassigned_x_is_not_live_after_assignment(self):
        node_id = self.find_node("x = 30")

        self.assertEqual(
            self.result.definitions[node_id],
            {"x"}
        )

        self.assertNotIn(
            "x",
            self.result.out_sets[node_id]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
