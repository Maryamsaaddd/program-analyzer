from dataclasses import dataclass, field
from typing import Dict, Set, List


@dataclass
class ReachingDefinitionsResult:
    function_name: str

    gen: Dict[int, Set[str]] = field(default_factory=dict)
    kill: Dict[int, Set[str]] = field(default_factory=dict)
    in_sets: Dict[int, Set[str]] = field(default_factory=dict)
    out_sets: Dict[int, Set[str]] = field(default_factory=dict)

    definitions: Dict[str, dict] = field(default_factory=dict)

    def to_dict(self):
        return {
            "function_name": self.function_name,

            "definitions": self.definitions,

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


def analyze_reaching_definitions(cfg):

    result = ReachingDefinitionsResult(
        function_name=cfg.function_name
    )

    # -------------------------------------------------
    # STEP 1: Collect all definitions in the CFG
    # -------------------------------------------------

    all_definitions = {}

    for node in cfg.nodes:

        if node.statement is None:
            continue

        for variable in node.statement.definitions:

            definition_id = f"D{node.id}_{variable}"

            all_definitions[definition_id] = {
                "id": definition_id,
                "variable": variable,
                "node": node.id,
                "line": node.statement.line,
                "statement": node.statement.code
            }

    result.definitions = all_definitions

    # -------------------------------------------------
    # STEP 2: Initialize GEN, KILL, IN and OUT
    # -------------------------------------------------

    predecessors = {
        node.id: set()
        for node in cfg.nodes
    }

    for edge in cfg.edges:
        predecessors[edge.target].add(edge.source)

    for node in cfg.nodes:

        node_id = node.id

        result.gen[node_id] = set()
        result.kill[node_id] = set()
        result.in_sets[node_id] = set()
        result.out_sets[node_id] = set()

        if node.statement is None:
            continue

        # GEN: Definitions created by this statement.
        for variable in node.statement.definitions:

            definition_id = f"D{node_id}_{variable}"

            result.gen[node_id].add(definition_id)

            # KILL: Other definitions of the same variable.
            for other_id, definition in all_definitions.items():

                if (
                    definition["variable"] == variable
                    and other_id != definition_id
                ):
                    result.kill[node_id].add(other_id)

    # -------------------------------------------------
    # STEP 3: Iterative data-flow analysis
    # -------------------------------------------------

    changed = True

    while changed:

        changed = False

        for node in cfg.nodes:

            node_id = node.id

            # IN[n] = Union of OUT of all predecessors.
            new_in = set()

            for predecessor in predecessors[node_id]:
                new_in.update(result.out_sets[predecessor])

            # OUT[n] = GEN[n] union (IN[n] - KILL[n]).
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
