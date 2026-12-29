from dataclasses import dataclass, field
from typing import Dict, Set
import re

from cfg.cfg_builder import build_cfg


@dataclass
class PointerAnalysisResult:
    function_name: str

    pointer_variables: Set[str] = field(default_factory=set)
    in_sets: Dict[int, Dict[str, Set[str]]] = field(default_factory=dict)
    out_sets: Dict[int, Dict[str, Set[str]]] = field(default_factory=dict)

    def to_dict(self):

        def convert(mapping):
            return {
                str(node_id): {
                    pointer: sorted(targets)
                    for pointer, targets in state.items()
                }
                for node_id, state in mapping.items()
            }

        return {
            "function_name": self.function_name,
            "pointer_variables": sorted(self.pointer_variables),
            "IN": convert(self.in_sets),
            "OUT": convert(self.out_sets)
        }


def analyze_pointer_analysis(cfg, parameters=None, initial_points_to=None):

    result = PointerAnalysisResult(
        function_name=cfg.function_name
    )

    initial_points_to = initial_points_to or {}

    # STEP 1: Identify pointer parameters.

    if parameters:
        for parameter in parameters:
            if "*" in parameter.type:
                result.pointer_variables.add(parameter.name)

    # STEP 2: Identify locally declared pointer variables.

    for node in cfg.nodes:

        statement = node.statement

        if statement is None or statement.type != "declaration":
            continue

        definitions = set(statement.definitions)

        matches = re.finditer(
            r'\*\s*([A-Za-z_]\w*)',
            statement.code
        )

        for match in matches:

            variable = match.group(1)

            if variable in definitions:
                result.pointer_variables.add(variable)

    # STEP 3: Initialize pointer states.

    def empty_state():
        return {
            pointer: set()
            for pointer in result.pointer_variables
        }

    def copy_state(state):
        return {
            pointer: set(targets)
            for pointer, targets in state.items()
        }

    # STEP 4: Build predecessor information.

    predecessors = {
        node.id: set()
        for node in cfg.nodes
    }

    for edge in cfg.edges:
        predecessors[edge.target].add(edge.source)

    for node in cfg.nodes:
        result.in_sets[node.id] = empty_state()
        result.out_sets[node.id] = empty_state()

    # STEP 5: Identify CFG entry node.

    entry_node = next(
        (
            node for node in cfg.nodes
            if node.type.lower() == "entry"
        ),
        None
    )

    if entry_node is None:
        raise ValueError("CFG does not contain an entry node")

    # STEP 6: Process pointer assignments.

    def update_pointer(lhs, rhs, state):

        if lhs not in result.pointer_variables:
            return

        # Strong update.
        state[lhs] = set()

        # p = &x
        address_match = re.fullmatch(
            r'&\s*([A-Za-z_]\w*)',
            rhs
        )

        if address_match:
            state[lhs].add(address_match.group(1))
            return

        # p = q
        if rhs in result.pointer_variables:
            state[lhs].update(state.get(rhs, set()))
            return

        # p = nullptr / NULL / 0
        if rhs in ("nullptr", "NULL", "0"):
            return

    # STEP 7: Define transfer function.

    def transfer(statement, state):

        new_state = copy_state(state)

        if statement is None:
            return new_state

        code = statement.code.strip().rstrip(";")

        if statement.type == "declaration":

            # Support multiple pointer declarations.
            # Example: int *p = &x, *q = &y;

            definitions = set(statement.definitions)
            declarators = code.split(",")

            for declarator in declarators:

                pointer_match = re.search(
                    r'\*\s*([A-Za-z_]\w*)',
                    declarator
                )

                if not pointer_match:
                    continue

                lhs = pointer_match.group(1)

                # Ignore dereferencing expressions.
                if lhs not in definitions:
                    continue

                if lhs not in result.pointer_variables:
                    continue

                if "=" not in declarator:
                    continue

                rhs = declarator.split("=", 1)[1].strip()

                update_pointer(lhs, rhs, new_state)

        else:

            # Handle ordinary pointer assignments.
            match = re.match(
                r'^\s*([A-Za-z_]\w*)\s*=\s*(.*?)\s*$',
                code
            )

            if not match:
                return new_state

            lhs = match.group(1)
            rhs = match.group(2).strip()

            update_pointer(lhs, rhs, new_state)

        return new_state

    # STEP 8: Intraprocedural fixed-point analysis.

    changed = True

    while changed:

        changed = False

        for node in cfg.nodes:

            node_id = node.id

            # IN = union of predecessor OUT states.
            new_in = empty_state()

            for predecessor in predecessors[node_id]:

                predecessor_out = result.out_sets[predecessor]

                for pointer in result.pointer_variables:
                    new_in[pointer].update(
                        predecessor_out[pointer]
                    )

            # Seed entry with incoming parameter information.
            if node_id == entry_node.id:

                for pointer, targets in initial_points_to.items():

                    if pointer in result.pointer_variables:
                        new_in[pointer].update(targets)

            # OUT = transfer(IN).
            new_out = transfer(
                node.statement,
                new_in
            )

            if (
                new_in != result.in_sets[node_id]
                or new_out != result.out_sets[node_id]
            ):

                result.in_sets[node_id] = new_in
                result.out_sets[node_id] = new_out

                changed = True

    return result


def analyze_program_pointer_parameters(program):

    functions = {
        function.name: function
        for function in program.functions
    }

    cfgs = {}
    results = {}

    # STEP 1: Build CFGs and perform initial analysis.

    for function in program.functions:

        cfg = build_cfg(function)
        cfgs[function.name] = cfg

        results[function.name] = analyze_pointer_analysis(
            cfg,
            function.parameters
        )

    # STEP 2: Interprocedural fixed-point iteration.

    changed = True

    while changed:

        changed = False

        # Collect incoming pointer information from all call sites.
        incoming_points_to = {
            function.name: {}
            for function in program.functions
        }

        for caller in program.functions:

            caller_cfg = cfgs[caller.name]
            caller_result = results[caller.name]

            for node in caller_cfg.nodes:

                statement = node.statement

                if statement is None:
                    continue

                for call in statement.call_details:

                    callee = functions.get(call.function_name)

                    if callee is None:
                        continue

                    for parameter, argument in zip(
                        callee.parameters,
                        call.arguments
                    ):

                        # Only pointer parameters.
                        if "*" not in parameter.type:
                            continue

                        # Only known pointer-variable arguments.
                        if argument not in caller_result.pointer_variables:
                            continue

                        targets = caller_result.in_sets[node.id].get(
                            argument,
                            set()
                        )

                        if parameter.name not in incoming_points_to[callee.name]:
                            incoming_points_to[callee.name][parameter.name] = set()

                        incoming_points_to[callee.name][parameter.name].update(
                            targets
                        )

        # Reanalyze functions using the newly collected information.
        for function in program.functions:

            new_result = analyze_pointer_analysis(
                cfgs[function.name],
                function.parameters,
                incoming_points_to[function.name]
            )

            old_result = results[function.name]

            if (
                new_result.in_sets != old_result.in_sets
                or new_result.out_sets != old_result.out_sets
            ):

                results[function.name] = new_result
                changed = True

    return results
