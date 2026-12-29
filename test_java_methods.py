import unittest

from parsers.java_parser import parse_java


class TestJavaMethods(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.program = parse_java("samples/java/CallGraphTest.java")

    def get_function(self, name):
        return next(
            function for function in self.program.functions
            if function.name == name
        )

    def test_all_methods_are_parsed(self):
        names = [function.name for function in self.program.functions]

        self.assertEqual(
            names,
            ["add", "multiply", "calculate", "main"]
        )

    def test_method_return_types(self):
        expected = {
            "add": "int",
            "multiply": "int",
            "calculate": "int",
            "main": "void",
        }

        for name, return_type in expected.items():
            with self.subTest(method=name):
                self.assertEqual(
                    self.get_function(name).return_type,
                    return_type
                )

    def test_method_parameters(self):
        expected = {
            "add": [("a", "int"), ("b", "int")],
            "multiply": [("x", "int"), ("y", "int")],
            "calculate": [("n", "int")],
            "main": [("args", "String")],
        }

        for name, parameters in expected.items():
            with self.subTest(method=name):
                actual = [
                    (parameter.name, parameter.type)
                    for parameter in self.get_function(name).parameters
                ]
                self.assertEqual(actual, parameters)

    def test_method_bodies_are_separate(self):
        expected = {
            "add": 1,
            "multiply": 1,
            "calculate": 3,
            "main": 2,
        }

        for name, count in expected.items():
            with self.subTest(method=name):
                self.assertEqual(
                    len(self.get_function(name).statements),
                    count
                )

    def test_method_call_details_in_declarations(self):
        calculate = self.get_function("calculate")

        sum_declaration = calculate.statements[0]
        result_declaration = calculate.statements[1]

        self.assertEqual(sum_declaration.type, "declaration")
        self.assertIn("add", sum_declaration.function_calls)

        self.assertEqual(result_declaration.type, "declaration")
        self.assertIn("multiply", result_declaration.function_calls)

    def test_main_method_call_details(self):
        main = self.get_function("main")

        self.assertEqual(main.statements[0].type, "declaration")
        self.assertIn("calculate", main.statements[0].function_calls)

        self.assertEqual(main.statements[1].type, "function_call")
        self.assertIn("println", main.statements[1].function_calls)


if __name__ == "__main__":
    unittest.main()
