import unittest

from parsers.cpp_parser import parse_cpp
from analyses.andersen_pointer_analysis import analyze_andersen


def analyze_file(filename):
    program = parse_cpp(f"samples/cpp/{filename}")
    return analyze_andersen(program)


class TestAndersenPointerAnalysis(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.address_result = analyze_file("test_pointer_analysis.cpp")
        cls.copy_result = analyze_file("test_pointer_copy.cpp")
        cls.branch_result = analyze_file("test_pointer_branches.cpp")
        cls.multiple_branch_result = analyze_file("test_pointer_branch_two_targets.cpp")
        cls.multiple_declaration_result = analyze_file("test_pointer_multiple_declarations.cpp")
        cls.loop_result = analyze_file("test_pointer_loop.cpp")
        cls.parameter_result = analyze_file("test_pointer_parameters.cpp")
        cls.nested_result = analyze_file("test_pointer_nested_calls.cpp")
        cls.load_store_result = analyze_file("test_andersen_load_store.cpp")
        cls.same_names_result = analyze_file("test_andersen_same_names.cpp")
        cls.recursive_result = analyze_file("test_andersen_recursive.cpp")

    def test_address_constraint(self):
        self.assertEqual(
            self.address_result.points_to["main::p"],
            {"main::x", "main::y"}
        )

    def test_copy_constraint(self):
        points_to = self.copy_result.points_to
        self.assertEqual(points_to["main::p"], {"main::x", "main::y"})
        self.assertEqual(points_to["main::q"], {"main::y"})

    def test_branch_targets_are_included(self):
        self.assertEqual(
            self.branch_result.points_to["main::p"],
            {"main::x", "main::y"}
        )

    def test_if_else_targets_are_included(self):
        self.assertEqual(
            self.multiple_branch_result.points_to["main::p"],
            {"main::x", "main::y", "main::z"}
        )

    def test_multiple_pointer_declarations(self):
        points_to = self.multiple_declaration_result.points_to
        self.assertEqual(points_to["main::p"], {"main::x"})
        self.assertEqual(points_to["main::q"], {"main::y"})

    def test_loop_assignments_are_flow_insensitive(self):
        self.assertEqual(
            self.loop_result.points_to["main::p"],
            {"main::x", "main::y"}
        )

    def test_function_parameter_propagation(self):
        points_to = self.parameter_result.points_to
        self.assertEqual(points_to["main::ptr"], {"main::x"})
        self.assertEqual(points_to["update::p"], {"main::x"})

    def test_nested_function_parameter_propagation(self):
        points_to = self.nested_result.points_to
        self.assertEqual(points_to["main::ptr"], {"main::x"})
        self.assertEqual(points_to["first::q"], {"main::x"})
        self.assertEqual(points_to["second::p"], {"main::x"})

    def test_pointer_to_pointer_address_constraint(self):
        self.assertEqual(
            self.load_store_result.points_to["main::pp"],
            {"main::p"}
        )

    def test_load_constraint(self):
        self.assertEqual(
            self.load_store_result.points_to["main::r"],
            {"main::x", "main::y"}
        )

    def test_store_constraint(self):
        self.assertEqual(
            self.load_store_result.points_to["main::p"],
            {"main::x", "main::y"}
        )

    def test_second_load_after_store(self):
        self.assertEqual(
            self.load_store_result.points_to["main::s"],
            {"main::x", "main::y"}
        )

    def test_alias_sets_are_symmetric(self):
        aliases = self.load_store_result.aliases
        for variable, alias_set in aliases.items():
            for alias in alias_set:
                self.assertIn(variable, aliases[alias])

    def test_aliases_share_at_least_one_target(self):
        aliases = self.load_store_result.aliases
        points_to = self.load_store_result.points_to
        for variable, alias_set in aliases.items():
            for alias in alias_set:
                self.assertTrue(points_to[variable] & points_to[alias])

    def test_serialization(self):
        data = self.load_store_result.to_dict()
        self.assertEqual(
            data["algorithm"],
            "Andersen Inclusion-Based Pointer Analysis"
        )
        self.assertIn("points_to", data)
        self.assertIn("aliases", data)
        self.assertIn("constraints", data)
        self.assertIn("iterations", data)

    def test_solver_reaches_fixed_point(self):
        self.assertGreater(self.load_store_result.iterations, 0)

    def test_same_variable_names_in_different_functions(self):
        points_to = self.same_names_result.points_to
        self.assertEqual(points_to["first::p"], {"first::x"})
        self.assertEqual(points_to["second::p"], {"second::y"})
        self.assertNotEqual(points_to["first::p"], points_to["second::p"])

    def test_pointer_return_propagation(self):
        result = analyze_file("test_andersen_pointer_return.cpp")

        self.assertEqual(
            result.points_to["main::ptr"],
            {"main::x"}
        )

        self.assertEqual(
            result.points_to["getPointer::p"],
            {"main::x"}
        )

        self.assertEqual(
            result.points_to["main::result"],
            {"main::x"}
        )

    def test_multiple_pointer_return_call_sites(self):
        result = analyze_file(
            "test_andersen_multiple_pointer_returns.cpp"
        )

        expected = {"main::x", "main::y"}

        self.assertEqual(
            result.points_to["getPointer::p"],
            expected
        )

        self.assertEqual(
            result.points_to["main::result1"],
            expected
        )

        self.assertEqual(
            result.points_to["main::result2"],
            expected
        )

    def test_direct_address_return(self):
        result = analyze_file("test_andersen_return_address.cpp")

        self.assertEqual(
            result.points_to["main::result"],
            {"getAddress::x"}
        )

    def test_recursive_function_parameter_propagation(self):
        points_to = self.recursive_result.points_to
        self.assertEqual(points_to["main::ptr"], {"main::x"})
        self.assertEqual(points_to["recursive::p"], {"main::x"})
        self.assertIn(
            {
                "destination": "recursive::p",
                "source": "recursive::p"
            },
            self.recursive_result.copy_constraints
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
