from dataclasses import dataclass, field
from typing import List
import re


@dataclass
class DanglingPointerFinding:
    function_name: str
    variable: str
    line: int
    message: str
    severity: str = "ERROR"

    def to_dict(self):
        return {
            "function": self.function_name,
            "variable": self.variable,
            "line": self.line,
            "message": self.message,
            "severity": self.severity
        }


@dataclass
class DanglingPointerResult:
    findings: List[DanglingPointerFinding] = field(default_factory=list)

    def to_dict(self):
        return {
            "analysis": "Dangling Pointer Return Analysis",
            "finding_count": len(self.findings),
            "findings": [
                finding.to_dict()
                for finding in self.findings
            ]
        }


def collect_statements(statements):
    for statement in statements:
        yield statement

        yield from collect_statements(statement.then_body)
        yield from collect_statements(statement.else_body)
        yield from collect_statements(statement.loop_body)

        if statement.init_statement:
            yield from collect_statements([statement.init_statement])

        if statement.increment_statement:
            yield from collect_statements([statement.increment_statement])

        for case in statement.cases:
            yield from collect_statements(case.body)

        yield from collect_statements(statement.default_body)


def analyze_dangling_pointer_returns(program):
    findings = []

    for function in program.functions:

        local_variables = set()
        static_variables = set()

        statements = list(
            collect_statements(function.statements)
        )

        # Identify local declarations and static local variables.
        for statement in statements:
            if statement.type != "declaration":
                continue

            code = statement.code.strip()

            for variable in statement.definitions:
                local_variables.add(variable)

                if re.search(r"\bstatic\b", code):
                    static_variables.add(variable)

        # Check returned addresses.
        for statement in statements:
            if statement.type != "return":
                continue

            match = re.fullmatch(
                r"\s*return\s+&\s*([A-Za-z_]\w*)\s*;?\s*",
                statement.code
            )

            if not match:
                continue

            variable = match.group(1)

            if (
                variable in local_variables
                and variable not in static_variables
            ):
                findings.append(
                    DanglingPointerFinding(
                        function_name=function.name,
                        variable=variable,
                        line=statement.line,
                        message=(
                            f"Returning the address of local variable "
                            f"'{variable}' creates a dangling pointer "
                            f"because its lifetime ends when the "
                            f"function returns."
                        )
                    )
                )

    return DanglingPointerResult(findings=findings)
