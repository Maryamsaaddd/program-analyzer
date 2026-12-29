from dataclasses import dataclass, field
from typing import Dict, Set
import re


@dataclass
class VeryBusyExpressionsResult:
    function_name: str

    gen: Dict[int, Set[str]] = field(default_factory=dict)
    kill: Dict[int, Set[str]] = field(default_factory=dict)
    in_sets: Dict[int, Set[str]] = field(default_factory=dict)
    out_sets: Dict[int, Set[str]] = field(default_factory=dict)

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "nodes": {
                str(node_id): {
                    "GEN": sorted(self.gen[node_id]),
                    "KILL": sorted(self.kill[node_id]),
                    "IN": sorted(self.in_sets[node_id]),
                    "OUT": sorted(self.out_sets[node_id])
                }
                for node_id in self.gen
            }
        }


def extract_expression(statement):
    """Extract a non-trivial arithmetic assignment expression."""

    if statement is None:
        return None

    code = statement.code.strip().rstrip(";")

    match = re.search(r"(?<![=!<>])=(?!=)", code)

    if not match:
        return None

    expression = code[match.end():].strip()

    while (
        expression.startswith("(")
        and expression.endswith(")")
    ):
        expression = expression[1:-1].strip()

    if not re.search(r"[+\-*/%]", expression):
        return None

    if "++" in expression or "--" in expression:
        return None

    return expression


def analyze_very_busy_expressions(cfg):

    result = VeryBusyExpressionsResult(
        function_name=cfg.function_name
    )

    # -------------------------------------------------
    # STEP 1: Build successor information
    # -------------------------------------------------

    successors = {
        node.id: set()
        for node in cfg.nodes
    }

    for edge in cfg.edges:
        successors[edge.source].add(edge.target)

    # -------------------------------------------------
    # STEP 2: Extract the expression universe
    # -------------------------------------------------

    node_expressions = {}
    universe = set()

    for node in cfg.nodes:

        expression = extract_expression(node.statement)

        node_expressions[node.id] = expression

        if expression is not None:
            universe.add(expression)

    # -------------------------------------------------
    # STEP 3: Initialize GEN, KILL, IN and OUT
    # -------------------------------------------------

    for node in cfg.nodes:

        node_id = node.id

        result.gen[node_id] = set()
        result.kill[node_id] = set()
        result.in_sets[node_id] = set(universe)
        result.out_sets[node_id] = set(universe)

        statement = node.statement

        if statement is None:
            continue

        defined_variables = set(statement.definitions)

        # GEN: Expression evaluated by this statement.
        expression = node_expressions[node_id]

        if expression is not None:

            expression_variables = set(
                re.findall(r"\b[A-Za-z_]\w*\b", expression)
            )

            # If the statement modifies an operand,
            # the old expression is not available afterward.
            if not (expression_variables & defined_variables):
                result.gen[node_id].add(expression)

        # KILL: Expressions invalidated by definitions.
        for expression in universe:

            expression_variables = set(
                re.findall(r"\b[A-Za-z_]\w*\b", expression)
            )

            if expression_variables & defined_variables:
                result.kill[node_id].add(expression)

    # -------------------------------------------------
    # STEP 4: Identify the exit node
    # -------------------------------------------------

    exit_nodes = [
        node.id
        for node in cfg.nodes
        if node.type == "exit"
    ]

    exit_id = exit_nodes[0] if exit_nodes else None

    # -------------------------------------------------
    # STEP 5: Iterative backward must-analysis
    # -------------------------------------------------

    changed = True

    while changed:

        changed = False

        for node in reversed(cfg.nodes):

            node_id = node.id

            if node_id == exit_id:

                new_out = set()

            else:

                succs = successors[node_id]

                if succs:

                    successor_ins = [
                        result.in_sets[successor]
                        for successor in succs
                    ]

                    new_out = set.intersection(*successor_ins)

                else:
                    new_out = set()

            new_in = (
                result.gen[node_id]
                | (new_out - result.kill[node_id])
            )

            if (
                new_in != result.in_sets[node_id]
                or new_out != result.out_sets[node_id]
            ):

                result.in_sets[node_id] = new_in
                result.out_sets[node_id] = new_out

                changed = True

    return result
