import os
import tempfile
import unittest

from parsers.java_parser import parse_java
from cfg.cfg_builder import build_cfg
from analyses.java_reference_analysis import analyze_java_references


class TestJavaReferenceAnalysis(unittest.TestCase):

    def analyze_method(self, source, method_name):
        temporary_file = tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".java",
            encoding="utf-8",
            delete=False
        )

        try:
            temporary_file.write(source)
            temporary_file.close()
            program = parse_java(temporary_file.name)
        finally:
            os.unlink(temporary_file.name)

        function = next(
            function
            for function in program.functions
            if function.name == method_name
        )

        cfg = build_cfg(function)

        return analyze_java_references(
            cfg,
            parameters=function.parameters
        )

    def test_new_object_allocation(self):
        source = """
        class Student {}

        class Test {
            void test() {
                Student first = new Student();
            }
        }
        """

        result = self.analyze_method(source, "test")

        self.assertEqual(
            result.points_to["first"],
            {"ALLOC:test:6:first"}
        )

    def test_reference_copy_creates_alias(self):
        source = """
        class Student {}

        class Test {
            void test() {
                Student first = new Student();
                Student second = first;
            }
        }
        """

        result = self.analyze_method(source, "test")

        self.assertEqual(
            result.points_to["first"],
            result.points_to["second"]
        )

        self.assertIn("second", result.aliases["first"])
        self.assertIn("first", result.aliases["second"])

    def test_null_declaration_has_no_alias(self):
        source = """
        class Student {}

        class Test {
            void test() {
                Student student = null;
            }
        }
        """

        result = self.analyze_method(source, "test")

        self.assertEqual(
            result.points_to["student"],
            {"NULL"}
        )

        self.assertEqual(result.aliases["student"], set())

    def test_null_assignment_removes_previous_target(self):
        source = """
        class Student {}

        class Test {
            void test() {
                Student student = new Student();
                student = null;
            }
        }
        """

        result = self.analyze_method(source, "test")

        self.assertEqual(
            result.points_to["student"],
            {"NULL"}
        )

    def test_branch_merge_combines_possible_targets(self):
        source = """
        class Student {}

        class Test {
            void test(boolean condition) {
                Student first = new Student();
                Student second = new Student();

                Student selected = first;

                if (condition) {
                    selected = second;
                }
            }
        }
        """

        result = self.analyze_method(source, "test")

        self.assertEqual(
            result.points_to["selected"],
            {
                "ALLOC:test:6:first",
                "ALLOC:test:7:second"
            }
        )

    def test_reference_parameter_is_external(self):
        source = """
        class Student {}

        class Test {
            void test(Student student) {
                student.getClass();
            }
        }
        """

        result = self.analyze_method(source, "test")

        self.assertEqual(
            result.points_to["student"],
            {"PARAM:test:student", "NULL"}
        )


if __name__ == "__main__":
    unittest.main()
