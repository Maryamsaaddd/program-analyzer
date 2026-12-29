import os
import tempfile
import unittest

from parsers.java_parser import parse_java
from cfg.cfg_builder import build_cfg
from analyses.java_null_dereference import (
    analyze_java_null_dereferences
)


class TestJavaNullDereference(unittest.TestCase):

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

        return analyze_java_null_dereferences(
            cfg,
            parameters=function.parameters
        )

    def test_detects_definite_null_dereference(self):
        source = """
        class Student {
            void getName() {}
        }

        class Test {
            void test() {
                Student student = null;
                student.getName();
            }
        }
        """

        result = self.analyze_method(source, "test")

        self.assertEqual(len(result.findings), 1)
        self.assertEqual(result.findings[0].variable, "student")
        self.assertEqual(result.findings[0].severity, "DEFINITE")

    def test_detects_null_after_reassignment(self):
        source = """
        class Student {
            void getName() {}
        }

        class Test {
            void test() {
                Student student = new Student();
                student = null;
                student.getName();
            }
        }
        """

        result = self.analyze_method(source, "test")

        self.assertEqual(len(result.findings), 1)
        self.assertEqual(result.findings[0].severity, "DEFINITE")

    def test_unknown_parameter_is_possible_null(self):
        source = """
        class Student {
            void getName() {}
        }

        class Test {
            void test(Student student) {
                student.getName();
            }
        }
        """

        result = self.analyze_method(source, "test")

        self.assertEqual(len(result.findings), 1)
        self.assertEqual(result.findings[0].severity, "POSSIBLE")

    def test_new_object_dereference_is_safe(self):
        source = """
        class Student {
            void getName() {}
        }

        class Test {
            void test() {
                Student student = new Student();
                student.getName();
            }
        }
        """

        result = self.analyze_method(source, "test")

        self.assertEqual(result.findings, [])

    def test_non_null_check_makes_dereference_safe(self):
        source = """
        class Student {
            void getName() {}
        }

        class Test {
            void test(Student student) {
                if (student != null) {
                    student.getName();
                }
            }
        }
        """

        result = self.analyze_method(source, "test")

        self.assertEqual(result.findings, [])

    def test_null_check_does_not_make_false_branch_safe(self):
        source = """
        class Student {
            void getName() {}
        }

        class Test {
            void test(Student student) {
                if (student == null) {
                    student.getName();
                }
            }
        }
        """

        result = self.analyze_method(source, "test")

        self.assertEqual(len(result.findings), 1)
        self.assertEqual(result.findings[0].severity, "DEFINITE")


if __name__ == "__main__":
    unittest.main()
