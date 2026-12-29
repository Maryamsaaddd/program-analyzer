from dataclasses import dataclass, field
from typing import Dict, List, Set

from analyses.live_variables import analyze_live_variables


@dataclass
class DeadCodeFinding:
    function_name: str
    variable: str
    line: int
    statement: str
    reason: str

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "variable": self.variable,
            "line": self.line,
            "statement": self.statement,
            "reason": self.reason,
            "severity": "warning"
        }


@dataclass
class DeadCodeResult:
    function_name: str
    findings: List[DeadCodeFinding] = field(default_factory=list)
    live_variables: Dict[int, Set[str]] = field(default_factory=dict)

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "findings": [
                finding.to_dict()
                for finding in self.findings
            ],
            "dead_store_count": len(self.findings),
            "live_variables": {
                str(node_id): sorted(variables)
                for node_id, variables in self.live_variables.items()
            }
        }


def _has_side_effects(statement):
    code = statement.code or ""

    if statement.function_calls or statement.call_details:
        return True

    side_effect_tokens = (
        "new ",
        "delete ",
        "throw ",
        "volatile"
    )

    return any(token in code for token in side_effect_tokens)


def _is_increment_or_decrement(statement):
    return statement.operation_kind in ("increment", "decrement")


def _is_simple_assignment(statement):
    if statement.type not in ("declaration", "assignment"):
        return False

    if _is_increment_or_decrement(statement):
        return (
            statement.is_builtin_operation
            and not statement.volatile_access
        )

    code = (statement.code or "").strip()

    if not code:
        return False

    compound_operators = (
        "+=", "-=", "*=", "/=", "%=",
        "&=", "|=", "^=", "<<=", ">>="
    )

    if any(operator in code for operator in compound_operators):
        return False

    if "++" in code or "--" in code:
        return False

    return True


def analyze_dead_code(cfg):
    """
    Detect dead stores and unused built-in increment/decrement operations.

    A definition is reported when its value is not live immediately
    after the statement.

    Declarations without initializers are excluded because they
    introduce variables but do not assign values.

    Function calls, volatile accesses, and overloaded operators are
    excluded conservatively.
    """

    live_result = analyze_live_variables(cfg)

    result = DeadCodeResult(
        function_name=cfg.function_name,
        live_variables={
            node_id: set(variables)
            for node_id, variables in live_result.out_sets.items()
        }
    )

    for node in cfg.nodes:
        statement = node.statement

        if statement is None:
            continue

        if not _is_simple_assignment(statement):
            continue

        if _has_side_effects(statement):
            continue

        definitions = set(statement.definitions)

        # A declaration without an initializer is not a value assignment.
        uninitialized = set(
            statement.uninitialized_definitions
        )
        definitions -= uninitialized

        if not definitions:
            continue

        live_after = live_result.out_sets.get(node.id, set())

        for variable in sorted(definitions):
            if variable not in live_after:

                if _is_increment_or_decrement(statement):
                    reason = (
                        f"The result of the built-in "
                        f"{statement.operation_kind} of '{variable}' "
                        "is never used."
                    )
                else:
                    reason = (
                        f"The value assigned to '{variable}' "
                        "is never used before being overwritten "
                        "or the function exits."
                    )

                result.findings.append(
                    DeadCodeFinding(
                        function_name=cfg.function_name,
                        variable=variable,
                        line=statement.line,
                        statement=statement.code,
                        reason=reason
                    )
                )

    result.findings.sort(
        key=lambda finding: (finding.line, finding.variable)
    )

    return result
