from dataclasses import dataclass, field
from typing import Dict, Set, List


@dataclass
class UninitializedVariableFinding:
    function_name: str
    variable: str
    line: int
    statement: str
    severity: str = "error"
    message: str = ""

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "variable": self.variable,
            "line": self.line,
            "statement": self.statement,
            "severity": self.severity,
            "message": self.message
        }


@dataclass
class UninitializedVariablesResult:
    function_name: str

    initialized_in: Dict[int, Set[str]] = field(default_factory=dict)
    initialized_out: Dict[int, Set[str]] = field(default_factory=dict)
    findings: List[UninitializedVariableFinding] = field(default_factory=list)

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "initialized_in": {
                str(node): sorted(variables)
                for node, variables in self.initialized_in.items()
            },
            "initialized_out": {
                str(node): sorted(variables)
                for node, variables in self.initialized_out.items()
            },
            "finding_count": len(self.findings),
            "findings": [finding.to_dict() for finding in self.findings]
        }


def analyze_uninitialized_variables(cfg, parameters=None):
    """
    Forward must-analysis for detecting local variables
    used before initialization.

    Function parameters are considered initialized at entry.
    Variables not declared locally or passed as parameters
    are excluded, avoiding false positives for global variables.
    """

    result = UninitializedVariablesResult(function_name=cfg.function_name)
    parameters = parameters or []

    initially_initialized = {
        parameter.name for parameter in parameters
    }

    # Track only local definitions and function parameters.
    tracked_variables = set(initially_initialized)

    for node in cfg.nodes:
        if node.statement is not None:
            tracked_variables.update(node.statement.definitions)

    predecessors = {node.id: set() for node in cfg.nodes}

    for edge in cfg.edges:
        predecessors[edge.target].add(edge.source)

    entry_nodes = {
        node.id for node in cfg.nodes if node.type == "entry"
    }

    for node in cfg.nodes:
        if node.id in entry_nodes:
            result.initialized_in[node.id] = set(initially_initialized)
            result.initialized_out[node.id] = set(initially_initialized)
        else:
            result.initialized_in[node.id] = set(tracked_variables)
            result.initialized_out[node.id] = set(tracked_variables)

    def transfer(node, incoming):
        statement = node.statement

        if statement is None:
            return set(incoming)

        outgoing = set(incoming)

        # Declarations without initializers remain uninitialized.
        outgoing.difference_update(
            statement.uninitialized_definitions
        )

        # Other definitions initialize their variables.
        initialized_definitions = (
            set(statement.definitions)
            - set(statement.uninitialized_definitions)
        )

        outgoing.update(initialized_definitions)

        return outgoing

    # Forward must-analysis: merge using intersection.
    changed = True

    while changed:
        changed = False

        for node in cfg.nodes:
            node_id = node.id

            if node_id in entry_nodes:
                continue

            pred_ids = predecessors[node_id]

            if pred_ids:
                incoming_sets = [
                    result.initialized_out[pred]
                    for pred in pred_ids
                ]

                new_in = set.intersection(
                    *(set(items) for items in incoming_sets)
                )
            else:
                new_in = set()

            new_out = transfer(node, new_in)

            if (
                new_in != result.initialized_in[node_id]
                or new_out != result.initialized_out[node_id]
            ):
                result.initialized_in[node_id] = new_in
                result.initialized_out[node_id] = new_out
                changed = True

    # Report local variables used before initialization.
    reported = set()

    for node in cfg.nodes:
        statement = node.statement

        if statement is None:
            continue

        initialized_before = result.initialized_in[node.id]

        for variable in statement.uses:

            # Ignore globals and identifiers outside our local scope model.
            if variable not in tracked_variables:
                continue

            if variable in initialized_before:
                continue

            key = (node.id, variable)

            if key in reported:
                continue

            reported.add(key)

            result.findings.append(
                UninitializedVariableFinding(
                    function_name=cfg.function_name,
                    variable=variable,
                    line=statement.line,
                    statement=statement.code,
                    severity="error",
                    message=(
                        f"Variable '{variable}' may be used "
                        "before initialization."
                    )
                )
            )

    result.findings.sort(
        key=lambda finding: (finding.line, finding.variable)
    )

    return result
