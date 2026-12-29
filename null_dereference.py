from dataclasses import dataclass, field
from typing import Dict, List, Set
import re

from analyses.pointer_analysis import analyze_pointer_analysis


NULL = "NULL"
NON_NULL = "NON_NULL"
UNKNOWN = "UNKNOWN"


@dataclass
class NullDereference:
    function_name: str
    variable: str
    line: int
    expression: str
    severity: str
    message: str

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "variable": self.variable,
            "line": self.line,
            "expression": self.expression,
            "severity": self.severity,
            "message": self.message
        }


@dataclass
class NullDereferenceResult:
    function_name: str
    pointer_variables: Set[str] = field(default_factory=set)
    in_sets: Dict[int, Dict[str, str]] = field(default_factory=dict)
    out_sets: Dict[int, Dict[str, str]] = field(default_factory=dict)
    findings: List[NullDereference] = field(default_factory=list)

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "pointer_variables": sorted(self.pointer_variables),
            "IN": {
                str(node): dict(state)
                for node, state in self.in_sets.items()
            },
            "OUT": {
                str(node): dict(state)
                for node, state in self.out_sets.items()
            },
            "findings": [
                finding.to_dict()
                for finding in self.findings
            ]
        }


def _copy_state(state):
    return dict(state)


def _join_states(states, pointers):
    """
    Join states from multiple control-flow paths.

    A pointer is:
    - NULL if all incoming paths say NULL.
    - NON_NULL if all incoming paths say NON_NULL.
    - UNKNOWN otherwise.
    """

    result = {}

    for pointer in pointers:
        values = {
            state.get(pointer, UNKNOWN)
            for state in states
        }

        if len(values) == 1:
            result[pointer] = next(iter(values))
        else:
            result[pointer] = UNKNOWN

    return result


def _extract_pointer_assignment(code, pointer_variables):
    code = code.strip().rstrip(";")

    match = re.match(
        r"^\s*([A-Za-z_]\w*)\s*=\s*(.*?)\s*$",
        code
    )

    if match:
        lhs = match.group(1)
        rhs = match.group(2).strip()

        if lhs in pointer_variables:
            return lhs, rhs

    # Handle declarations such as:
    # int* p = nullptr;
    # int *p = &x;

    match = re.search(
        r"\*\s*([A-Za-z_]\w*)\s*=\s*(.*?)\s*$",
        code
    )

    if match:
        lhs = match.group(1)
        rhs = match.group(2).strip()

        if lhs in pointer_variables:
            return lhs, rhs

    return None


def _assignment_state(rhs, state, pointer_variables):
    rhs = rhs.strip().rstrip(";")

    if rhs in ("nullptr", "NULL", "0"):
        return NULL

    if rhs.startswith("&"):
        return NON_NULL

    if rhs in pointer_variables:
        return state.get(rhs, UNKNOWN)

    # An allocation expression produces a non-null pointer
    # only when allocation success is guaranteed.
    # In C++, new can throw; malloc can return NULL.
    if re.match(r"^new\b", rhs):
        return NON_NULL

    return UNKNOWN


def _extract_dereferences(code, pointer_variables):
    """
    Find simple unary pointer dereferences and arrow accesses.

    This deliberately avoids treating ordinary multiplication
    such as a * p as a pointer dereference.
    """

    found = []

    # Match unary *p after operators or expression delimiters.
    unary_pattern = re.compile(
        r"(?:^|[=(:,!+\-/%&|?{};]|\breturn\s+)"
        r"\s*\*\s*([A-Za-z_]\w*)"
    )

    for match in unary_pattern.finditer(code):
        variable = match.group(1)

        if variable in pointer_variables:
            found.append((variable, match.group(0).strip()))

    # Match p->member.
    arrow_pattern = re.compile(
        r"\b([A-Za-z_]\w*)\s*->\s*[A-Za-z_]\w*"
    )

    for match in arrow_pattern.finditer(code):
        variable = match.group(1)

        if variable in pointer_variables:
            found.append((variable, match.group(0)))

    return found


def _refine_condition(state, expression, edge_label):
    """
    Refine a pointer state along TRUE/FALSE CFG edges
    for simple nullptr comparisons.
    """

    new_state = _copy_state(state)
    expression = (expression or "").strip()

    match = re.search(
        r"\b([A-Za-z_]\w*)\s*(==|!=)\s*(nullptr|NULL|0)\b",
        expression
    )

    if not match:
        match = re.search(
            r"\b(nullptr|NULL|0)\s*(==|!=)\s*([A-Za-z_]\w*)\b",
            expression
        )

        if not match:
            return new_state

        pointer = match.group(3)
        operator = match.group(2)

    else:
        pointer = match.group(1)
        operator = match.group(2)

    if pointer not in new_state:
        return new_state

    is_true_edge = edge_label.upper() == "TRUE"

    pointer_is_null = (
        is_true_edge if operator == "==" else not is_true_edge
    )

    new_state[pointer] = NULL if pointer_is_null else NON_NULL

    return new_state


def analyze_null_dereferences(cfg, parameters=None):
    """
    Perform a forward null-state analysis and report possible
    or definite null-pointer dereferences.

    Supported:
    - nullptr, NULL and 0 assignments
    - address assignments
    - simple pointer copies
    - if/else null checks
    - unary *pointer dereferences
    - pointer->member accesses
    """

    pointer_result = analyze_pointer_analysis(
        cfg,
        parameters
    )

    pointers = set(pointer_result.pointer_variables)

    result = NullDereferenceResult(
        function_name=cfg.function_name,
        pointer_variables=pointers
    )

    if not pointers:
        return result

    successors = {
        node.id: []
        for node in cfg.nodes
    }

    predecessors = {
        node.id: []
        for node in cfg.nodes
    }

    for edge in cfg.edges:
        successors[edge.source].append(edge)
        predecessors[edge.target].append(edge)

    entry = next(
        (
            node for node in cfg.nodes
            if node.type.lower() == "entry"
        ),
        None
    )

    if entry is None:
        raise ValueError("CFG does not contain an entry node")

    def empty_state():
        return {
            pointer: UNKNOWN
            for pointer in pointers
        }

    for node in cfg.nodes:
        result.in_sets[node.id] = empty_state()
        result.out_sets[node.id] = empty_state()

    def transfer(statement, incoming):
        outgoing = _copy_state(incoming)

        if statement is None:
            return outgoing

        assignment = _extract_pointer_assignment(
            statement.code,
            pointers
        )

        if assignment:
            lhs, rhs = assignment
            outgoing[lhs] = _assignment_state(
                rhs,
                incoming,
                pointers
            )

        return outgoing

    # Fixed-point iteration.
    changed = True
    iteration = 0
    max_iterations = max(100, len(cfg.nodes) * 20)

    while changed and iteration < max_iterations:
        changed = False
        iteration += 1

        for node in cfg.nodes:
            incoming_states = []

            if node.id == entry.id:
                incoming_states.append(empty_state())

            for edge in predecessors[node.id]:
                predecessor_state = result.out_sets[edge.source]

                predecessor_node = next(
                    item for item in cfg.nodes
                    if item.id == edge.source
                )

                expression = (
                    predecessor_node.statement.expression
                    if predecessor_node.statement
                    else None
                )

                refined = _refine_condition(
                    predecessor_state,
                    expression,
                    edge.label
                )

                incoming_states.append(refined)

            new_in = (
                _join_states(incoming_states, pointers)
                if incoming_states
                else empty_state()
            )

            new_out = transfer(
                node.statement,
                new_in
            )

            if (
                new_in != result.in_sets[node.id]
                or new_out != result.out_sets[node.id]
            ):
                result.in_sets[node.id] = new_in
                result.out_sets[node.id] = new_out
                changed = True

    # Collect findings after the fixed point has stabilized.
    findings = []

    for node in cfg.nodes:
        statement = node.statement

        if statement is None:
            continue

        # Compound control-flow nodes contain the source code of
        # their nested bodies. Those bodies have their own CFG nodes,
        # so inspecting them here would produce duplicate findings.
        if statement.type in (
            "if",
            "while",
            "for",
            "do_while",
            "switch"
        ):
            continue

        dereferences = _extract_dereferences(
            statement.code,
            pointers
        )

        for variable, expression in dereferences:
            state = result.in_sets[node.id].get(
                variable,
                UNKNOWN
            )

            if state == NULL:
                severity = "definite"

                message = (
                    f"Pointer '{variable}' is definitely null "
                    f"when dereferenced."
                )

            elif state == UNKNOWN:
                severity = "possible"

                message = (
                    f"Pointer '{variable}' may be null "
                    f"when dereferenced."
                )

            else:
                continue

            findings.append(
                NullDereference(
                    function_name=cfg.function_name,
                    variable=variable,
                    line=statement.line,
                    expression=expression,
                    severity=severity,
                    message=message
                )
            )

    result.findings = findings

    return result
