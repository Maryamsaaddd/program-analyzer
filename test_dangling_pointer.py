import unittest

from parsers.cpp_parser import parse_cpp
from analyses.dangling_pointer import analyze_dangling_pointer_returns


def analyze_file(filename):
    program = parse_cpp(f"samples/cpp/{filename}")
    return analyze_dangling_pointer_returns(program)


class TestDanglingPointer(unittest.TestCase):

    def test_detects_returned_local_address(self):
        result = analyze_file("test_andersen_dangling_return.cpp")

        self.assertEqual(len(result.findings), 1)
        self.assertEqual(result.findings[0].function_name, "getPointer")
        self.assertEqual(result.findings[0].variable, "x")
        self.assertEqual(result.findings[0].severity, "ERROR")

    def test_does_not_report_static_local_address(self):
        result = analyze_file("test_andersen_return_address.cpp")

        self.assertEqual(len(result.findings), 0)

    def test_finding_contains_source_line(self):
        result = analyze_file("test_andersen_dangling_return.cpp")

        self.assertEqual(result.findings[0].line, 3)

    def test_result_serialization(self):
        result = analyze_file("test_andersen_dangling_return.cpp")
        data = result.to_dict()

        self.assertEqual(
            data["analysis"],
            "Dangling Pointer Return Analysis"
        )
        self.assertEqual(data["finding_count"], 1)
        self.assertEqual(len(data["findings"]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
