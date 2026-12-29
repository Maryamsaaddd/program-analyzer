import os
import tempfile
import unittest

from parsers.java_parser import parse_java


class TestJavaVariableTypes(unittest.TestCase):

    def setUp(self):
        self.source = """
        class Student {}

        public class TypeTest {
            public static void testTypes(Student student) {
                int age = 20;
                double salary = 5000.5;
                boolean active = true;
                String name = "Maryam";
                Student another = student;
                int[] numbers = new int[5];
                Student[] students = new Student[3];

                for (int i = 0; i < 10; i++) {
                    age = age + i;
                }
            }
        }
        """

        self.temp_file = tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".java",
            delete=False
        )
        self.temp_file.write(self.source)
        self.temp_file.close()

        self.program = parse_java(self.temp_file.name)
        self.method = next(
            function
            for function in self.program.functions
            if function.name == "testTypes"
        )

    def tearDown(self):
        os.unlink(self.temp_file.name)

    def test_primitive_and_reference_variable_types(self):
        expected = {
            "age": "int",
            "salary": "double",
            "active": "boolean",
            "name": "String",
            "another": "Student",
            "numbers": "int[]",
            "students": "Student[]"
        }

        actual = {}

        for statement in self.method.statements:
            actual.update(statement.variable_types)

        self.assertEqual(actual, expected)

    def test_for_loop_initializer_type(self):
        loop = next(
            statement
            for statement in self.method.statements
            if statement.type == "for"
        )

        self.assertEqual(
            loop.init_statement.variable_types,
            {"i": "int"}
        )

    def test_method_parameter_type_is_preserved(self):
        self.assertEqual(
            [(parameter.name, parameter.type)
             for parameter in self.method.parameters],
            [("student", "Student")]
        )

    def test_variable_types_are_serialized(self):
        declaration = next(
            statement
            for statement in self.method.statements
            if statement.variable_types.get("another") == "Student"
        )

        serialized = declaration.to_dict()

        self.assertEqual(
            serialized["variable_types"],
            {"another": "Student"}
        )


if __name__ == "__main__":
    unittest.main()
