import unittest

from parsers.java_parser import parse_java


class TestJavaReferences(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        program = parse_java(
            "samples/java/ReferenceAnalysisTest.java"
        )

        cls.functions = {
            function.name: function
            for function in program.functions
        }

    def test_method_call_receiver_is_a_use(self):
        statements = self.functions["testAliases"].statements

        call = statements[2]

        self.assertEqual(call.code, "second.getName();")
        self.assertEqual(call.uses, ["second"])

    def test_null_method_call_receiver_is_a_use(self):
        statements = self.functions["testNull"].statements

        call = statements[1]

        self.assertEqual(call.uses, ["student"])

    def test_receiver_after_null_assignment_is_a_use(self):
        statements = self.functions["testNullAssignment"].statements

        call = statements[2]

        self.assertEqual(call.uses, ["student"])

    def test_null_check_body_tracks_receiver(self):
        statements = self.functions["testNullCheck"].statements

        condition = statements[0]

        self.assertEqual(condition.uses, ["student"])

        nested_call = condition.then_body[0].block_body[0]

        self.assertEqual(nested_call.uses, ["student"])

    def test_method_arguments_are_uses(self):
        program = parse_java("samples/java/ReferenceAnalysisTest.java")

        source = """
        class ArgumentTest {
            void test(Student second) {
                System.out.println(second);
            }
        }
        """

        import javalang
        from parsers.java_parser import get_references

        tree = javalang.parse.parse(source)
        method_call = next(
            node
            for _, node in tree.filter(
                javalang.tree.MethodInvocation
            )
        )

        self.assertEqual(
            sorted(get_references(method_call)),
            ["second"]
        )

    def test_class_qualified_call_does_not_add_class_as_variable(self):
        source = """
        class QualifiedCallTest {
            void test() {
                System.out.println("Hello");
            }
        }
        """

        import javalang
        from parsers.java_parser import get_references

        tree = javalang.parse.parse(source)
        method_call = next(
            node
            for _, node in tree.filter(
                javalang.tree.MethodInvocation
            )
        )

        self.assertEqual(get_references(method_call), set())


if __name__ == "__main__":
    unittest.main(verbosity=2)
