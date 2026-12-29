import unittest

from parsers.java_parser import parse_java
from cfg.cfg_builder import build_cfg


class TestJavaBreakContinue(unittest.TestCase):

    def setUp(self):
        self.program = parse_java(
            "samples/java/BreakContinueTest.java"
        )

    def get_function(self, name):
        return next(
            function for function in self.program.functions
            if function.name == name
        )

    def test_while_parses_break_and_continue(self):
        function = self.get_function("testWhile")
        cfg = build_cfg(function)

        break_nodes = [
            node for node in cfg.nodes
            if node.type == "break"
        ]
        continue_nodes = [
            node for node in cfg.nodes
            if node.type == "continue"
        ]

        self.assertEqual(len(break_nodes), 1)
        self.assertEqual(len(continue_nodes), 1)

    def test_while_continue_returns_to_condition(self):
        function = self.get_function("testWhile")
        cfg = build_cfg(function)

        loop = next(
            node for node in cfg.nodes
            if node.type == "while"
        )
        continue_node = next(
            node for node in cfg.nodes
            if node.type == "continue"
        )

        edge_exists = any(
            edge.source == continue_node.id
            and edge.target == loop.id
            for edge in cfg.edges
        )

        self.assertTrue(edge_exists)

    def test_while_break_exits_loop(self):
        function = self.get_function("testWhile")
        cfg = build_cfg(function)

        break_node = next(
            node for node in cfg.nodes
            if node.type == "break"
        )
        return_node = next(
            node for node in cfg.nodes
            if node.type == "return"
        )

        edge_exists = any(
            edge.source == break_node.id
            and edge.target == return_node.id
            for edge in cfg.edges
        )

        self.assertTrue(edge_exists)

    def test_for_continue_executes_increment(self):
        function = self.get_function("testFor")
        cfg = build_cfg(function)

        continue_node = next(
            node for node in cfg.nodes
            if node.type == "continue"
        )
        increment_node = next(
            node for node in cfg.nodes
            if node.type == "assignment"
            and node.label == "i++"
        )

        edge_exists = any(
            edge.source == continue_node.id
            and edge.target == increment_node.id
            for edge in cfg.edges
        )

        self.assertTrue(edge_exists)

    def test_for_break_exits_loop(self):
        function = self.get_function("testFor")
        cfg = build_cfg(function)

        break_node = next(
            node for node in cfg.nodes
            if node.type == "break"
        )
        return_node = next(
            node for node in cfg.nodes
            if node.type == "return"
        )

        edge_exists = any(
            edge.source == break_node.id
            and edge.target == return_node.id
            for edge in cfg.edges
        )

        self.assertTrue(edge_exists)


if __name__ == "__main__":
    unittest.main()
