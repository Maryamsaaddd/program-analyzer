from dataclasses import dataclass, field
from typing import Dict, Set
import re


@dataclass
class AvailableExpressionsResult:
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
    """
    Extract a non-trivial arithmetic expression from
    a declaration or assignment.
    """

    if statement is None:
        return None

    code = statement.code.strip().rstrip(";")

    # Find the right-hand side of an assignment.
    match = re.search(r"(?<![=!<>])=(?!=)", code)

    if not match:
        return None

    expression = code[match.end():].strip()

    # Remove surrounding parentheses.
    while (
        expression.startswith("(")
        and expression.endswith(")")
    ):
        expression = expression[1:-1].strip()

    # Only retain expressions containing arithmetic operators.
    if not re.search(r"[+\-*/%]", expression):
        return None

    # Ignore increment/decrement expressions.
    if "++" in expression or "--" in expression:
        return None

    return expression


def analyze_available_expressions(cfg):

    result = AvailableExpressionsResult(
        function_name=cfg.function_name
    )

    # -------------------------------------------------
    # STEP 1: Build predecessor information
    # -------------------------------------------------

    predecessors = {
        node.id: set()
        for node in cfg.nodes
    }

    for edge in cfg.edges:
        predecessors[edge.target].add(edge.source)

    # -------------------------------------------------
    # STEP 2: Extract all expressions in the CFG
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

        # GEN: Expression computed by this statement.
        expression = node_expressions[node_id]

        if expression is not None:

            expression_variables = set(
                re.findall(
                    r"\b[A-Za-z_]\w*\b",
                    expression
                )
            )

            # An expression involving a variable defined
            # by this statement is not available afterward.
            if not (expression_variables & defined_variables):
                result.gen[node_id].add(expression)

        # KILL: Expressions involving modified variables.
        for expression in universe:

            expression_variables = set(
                re.findall(
                    r"\b[A-Za-z_]\w*\b",
                    expression
                )
            )

            if expression_variables & defined_variables:
                result.kill[node_id].add(expression)

    # -------------------------------------------------
    # STEP 4: Identify the entry node
    # -------------------------------------------------

    entry_nodes = [
        node.id
        for node in cfg.nodes
        if node.type == "entry"
    ]

    entry_id = entry_nodes[0] if entry_nodes else None

    # -------------------------------------------------
    # STEP 5: Iterative forward must-analysis
    # -------------------------------------------------

    changed = True

    while changed:

        changed = False

        for node in cfg.nodes:

            node_id = node.id

            if node_id == entry_id:

                new_in = set()

            else:

                preds = predecessors[node_id]

                if preds:

                    predecessor_outs = [
                        result.out_sets[pred]
                        for pred in preds
                    ]

                    new_in = set.intersection(
                        *predecessor_outs
                    )

                else:
                    new_in = set()

            new_out = (
                result.gen[node_id]
                | (new_in - result.kill[node_id])
            )

            if (
                new_in != result.in_sets[node_id]
                or new_out != result.out_sets[node_id]
            ):

                result.in_sets[node_id] = new_in
                result.out_sets[node_id] = new_out

                changed = True

    return result
