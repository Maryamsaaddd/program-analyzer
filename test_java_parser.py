import unittest

from parsers.java_parser import parse_java
from cfg.cfg_builder import build_cfg


class TestJavaParser(unittest.TestCase):

    def test_basic_java_parsing(self):
        program = parse_java("samples/java/Test.java")

        self.assertEqual(program.language, "Java")
        self.assertEqual(len(program.functions), 1)

        function = program.functions[0]

        self.assertEqual(function.name, "main")
        self.assertEqual(function.return_type, "void")
        self.assertEqual(function.parameters[0].name, "args")

    def test_variable_declarations(self):
        program = parse_java("samples/java/Test.java")
        statements = program.functions[0].statements

        self.assertEqual(statements[0].definitions, ["x"])
        self.assertEqual(statements[1].definitions, ["y"])
        self.assertEqual(statements[2].definitions, ["z"])
        self.assertEqual(statements[2].uses, ["x", "y"])

    def test_assignment(self):
        program = parse_java("samples/java/Test.java")
        statements = program.functions[0].statements

        assignment = next(
            statement for statement in statements
            if statement.type == "assignment"
        )

        self.assertEqual(assignment.definitions, ["x"])
        self.assertEqual(assignment.code, "x = 30;")

    def test_function_call(self):
        program = parse_java("samples/java/Test.java")
        statements = program.functions[0].statements

        call = next(
            statement for statement in statements
            if statement.type == "function_call"
        )

        self.assertIn("println", call.function_calls)
        self.assertIn("z", call.uses)

    def test_cfg_basic(self):
        program = parse_java("samples/java/Test.java")
        cfg = build_cfg(program.functions[0])

        self.assertGreater(len(cfg.nodes), 0)
        self.assertGreater(len(cfg.edges), 0)

        node_types = {node.type for node in cfg.nodes}

        self.assertIn("entry", node_types)
        self.assertIn("exit", node_types)

    def test_control_flow_structures(self):
        program = parse_java("samples/java/ControlFlowTest.java")
        statements = program.functions[0].statements

        statement_types = [statement.type for statement in statements]

        self.assertIn("if", statement_types)
        self.assertIn("while", statement_types)
        self.assertIn("for", statement_types)
        self.assertIn("do_while", statement_types)
        self.assertIn("return", statement_types)

    def test_if_branches(self):
        program = parse_java("samples/java/ControlFlowTest.java")
        statements = program.functions[0].statements

        if_statement = next(
            statement for statement in statements
            if statement.type == "if"
        )

        self.assertEqual(if_statement.expression, "n > 0")
        self.assertEqual(len(if_statement.then_body), 1)
        self.assertEqual(len(if_statement.else_body), 1)

        then_block = if_statement.then_body[0]
        else_block = if_statement.else_body[0]

        self.assertEqual(then_block.type, "block")
        self.assertEqual(else_block.type, "block")

        self.assertEqual(
            then_block.block_body[0].definitions,
            ["result"]
        )
        self.assertEqual(
            else_block.block_body[0].definitions,
            ["result"]
        )

    def test_while_loop(self):
        program = parse_java("samples/java/ControlFlowTest.java")
        statements = program.functions[0].statements

        loop = next(
            statement for statement in statements
            if statement.type == "while"
        )

        self.assertEqual(loop.expression, "result < 20")
        self.assertEqual(len(loop.loop_body), 1)

        loop_block = loop.loop_body[0]

        self.assertEqual(loop_block.type, "block")
        self.assertEqual(
            loop_block.block_body[0].definitions,
            ["result"]
        )

    def test_for_loop(self):
        program = parse_java("samples/java/ControlFlowTest.java")
        statements = program.functions[0].statements

        loop = next(
            statement for statement in statements
            if statement.type == "for"
        )

        self.assertEqual(loop.expression, "i < 3")
        self.assertIsNotNone(loop.init_statement)
        self.assertEqual(loop.init_statement.code, "int i = 0;")
        self.assertEqual(loop.init_statement.definitions, ["i"])

        self.assertIsNotNone(loop.increment_statement)
        self.assertEqual(loop.increment_statement.code, "i++")
        self.assertEqual(loop.increment_statement.operation_kind, "increment")
        self.assertEqual(len(loop.loop_body), 1)
        self.assertEqual(loop.loop_body[0].type, "block")

    def test_do_while_loop(self):
        program = parse_java("samples/java/ControlFlowTest.java")
        statements = program.functions[0].statements

        loop = next(
            statement for statement in statements
            if statement.type == "do_while"
        )

        self.assertEqual(loop.expression, "result > 10")
        self.assertEqual(len(loop.loop_body), 1)
        self.assertEqual(loop.loop_body[0].type, "block")

    def test_control_flow_graph(self):
        program = parse_java("samples/java/ControlFlowTest.java")
        cfg = build_cfg(program.functions[0])

        node_types = {node.type for node in cfg.nodes}

        self.assertIn("entry", node_types)
        self.assertIn("exit", node_types)
        self.assertIn("if", node_types)
        self.assertIn("while", node_types)
        self.assertIn("for", node_types)
        self.assertIn("do_while", node_types)

        self.assertEqual(len(cfg.nodes), 16)
        self.assertEqual(len(cfg.edges), 19)

    def test_readable_cfg_labels(self):
        program = parse_java("samples/java/ControlFlowTest.java")
        cfg = build_cfg(program.functions[0])

        labels = [node.label for node in cfg.nodes]

        self.assertIn("n > 0", labels)
        self.assertIn("result < 20", labels)
        self.assertIn("i < 3", labels)
        self.assertIn("result > 10", labels)
        self.assertIn("i++", labels)

    def test_switch_cases(self):
        program = parse_java("samples/java/SwitchTest.java")
        statements = program.functions[0].statements

        switch_statement = next(
            statement for statement in statements
            if statement.type == "switch"
        )

        self.assertEqual(switch_statement.expression, "option")
        self.assertEqual(len(switch_statement.cases), 4)

        values = [case.value for case in switch_statement.cases]

        self.assertEqual(values, ["1", "2", "3", "default"])

    def test_switch_case_source_lines(self):
        program = parse_java("samples/java/SwitchTest.java")
        statements = program.functions[0].statements

        switch_statement = next(
            statement for statement in statements
            if statement.type == "switch"
        )

        actual_lines = [case.line for case in switch_statement.cases]

        self.assertEqual(actual_lines, [7, 11, 15, 18])

    def test_switch_case_labels_and_default(self):
        program = parse_java("samples/java/SwitchTest.java")
        statements = program.functions[0].statements

        switch_statement = next(
            statement for statement in statements
            if statement.type == "switch"
        )

        cases = switch_statement.cases

        self.assertEqual(cases[0].labels, ["1"])
        self.assertEqual(cases[1].labels, ["2"])
        self.assertEqual(cases[2].labels, ["3"])

        self.assertFalse(cases[0].is_default)
        self.assertFalse(cases[1].is_default)
        self.assertFalse(cases[2].is_default)
        self.assertTrue(cases[3].is_default)

    def test_switch_case_bodies(self):
        program = parse_java("samples/java/SwitchTest.java")
        statements = program.functions[0].statements

        switch_statement = next(
            statement for statement in statements
            if statement.type == "switch"
        )

        cases = switch_statement.cases

        self.assertEqual(cases[0].body[0].definitions, ["result"])
        self.assertEqual(cases[1].body[0].definitions, ["result"])
        self.assertEqual(cases[2].body[0].definitions, ["result"])

        self.assertEqual(cases[0].body[-1].type, "break")
        self.assertEqual(cases[1].body[-1].type, "break")
        self.assertEqual(cases[3].body[0].type, "assignment")

    def test_switch_control_flow_graph(self):
        program = parse_java("samples/java/SwitchTest.java")
        cfg = build_cfg(program.functions[0])

        node_types = {node.type for node in cfg.nodes}

        self.assertIn("entry", node_types)
        self.assertIn("exit", node_types)
        self.assertIn("switch", node_types)

        self.assertGreater(len(cfg.nodes), 0)
        self.assertGreater(len(cfg.edges), 0)

    def test_nested_switch_case_source_lines(self):
        program = parse_java("samples/java/NestedSwitchTest.java")
        statements = program.functions[0].statements

        outer_switch = next(
            statement for statement in statements
            if statement.type == "switch"
        )

        self.assertEqual(
            [case.line for case in outer_switch.cases],
            [6, 16, 19]
        )

        inner_switch = next(
            statement for statement in outer_switch.cases[0].body
            if statement.type == "switch"
        )

        self.assertEqual(
            [case.line for case in inner_switch.cases],
            [9, 12]
        )

    def test_nested_blocks_are_preserved(self):
        program = parse_java("samples/java/NestedBlocksTest.java")
        statements = program.functions[0].statements

        self.assertEqual(statements[0].type, "declaration")
        self.assertEqual(statements[0].definitions, ["result"])

        outer_block = statements[1]

        self.assertEqual(outer_block.type, "block")
        self.assertEqual(len(outer_block.block_body), 4)

        self.assertEqual(
            outer_block.block_body[0].definitions,
            ["first"]
        )

        self.assertEqual(
            outer_block.block_body[1].definitions,
            ["result"]
        )

        inner_block = outer_block.block_body[2]

        self.assertEqual(inner_block.type, "block")
        self.assertEqual(len(inner_block.block_body), 2)

        self.assertEqual(
            inner_block.block_body[0].definitions,
            ["second"]
        )

        self.assertEqual(
            inner_block.block_body[1].definitions,
            ["result"]
        )

        self.assertEqual(
            outer_block.block_body[3].definitions,
            ["result"]
        )

        self.assertEqual(statements[2].type, "return")

    def test_nested_blocks_do_not_create_cfg_nodes(self):
        program = parse_java("samples/java/NestedBlocksTest.java")
        cfg = build_cfg(program.functions[0])

        node_types = {node.type for node in cfg.nodes}

        self.assertNotIn("block", node_types)

        labels = [node.label for node in cfg.nodes]

        self.assertTrue(
            any("int first = input + 1" in label for label in labels)
        )

        self.assertTrue(
            any("int second = first + 2" in label for label in labels)
        )

        self.assertTrue(
            any("result = result + 3" in label for label in labels)
        )


if __name__ == "__main__":
    unittest.main()
