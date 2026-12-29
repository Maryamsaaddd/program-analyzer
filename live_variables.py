from dataclasses import dataclass, field
from typing import Dict, Set


@dataclass
class LiveVariablesResult:
    function_name: str

    use: Dict[int, Set[str]] = field(default_factory=dict)
    definitions: Dict[int, Set[str]] = field(default_factory=dict)
    in_sets: Dict[int, Set[str]] = field(default_factory=dict)
    out_sets: Dict[int, Set[str]] = field(default_factory=dict)

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "nodes": {
                str(node_id): {
                    "USE": sorted(self.use[node_id]),
                    "DEF": sorted(self.definitions[node_id]),
                    "IN": sorted(self.in_sets[node_id]),
                    "OUT": sorted(self.out_sets[node_id])
                }
                for node_id in self.use
            }
        }


def analyze_live_variables(cfg):

    result = LiveVariablesResult(
        function_name=cfg.function_name
    )

    # Build successor information.
    successors = {
        node.id: set()
        for node in cfg.nodes
    }

    for edge in cfg.edges:
        successors[edge.source].add(edge.target)

    # Initialize USE, DEF, IN and OUT.
    for node in cfg.nodes:

        node_id = node.id

        result.use[node_id] = set()
        result.definitions[node_id] = set()
        result.in_sets[node_id] = set()
        result.out_sets[node_id] = set()

        if node.statement is None:
            continue

        # USE: Variables read by the statement.
        result.use[node_id] = set(node.statement.uses)

        # DEF: Variables defined by the statement.
        result.definitions[node_id] = set(
            node.statement.definitions
        )

    # Backward data-flow analysis.
    changed = True

    while changed:

        changed = False

        # Process nodes in reverse order.
        for node in reversed(cfg.nodes):

            node_id = node.id

            # OUT[n] = Union of IN of all successors.
            new_out = set()

            for successor in successors[node_id]:
                new_out.update(result.in_sets[successor])

            # IN[n] = USE[n] union (OUT[n] - DEF[n]).
            new_in = (
                result.use[node_id]
                | (new_out - result.definitions[node_id])
            )

            if (
                new_in != result.in_sets[node_id]
                or new_out != result.out_sets[node_id]
            ):

                result.in_sets[node_id] = new_in
                result.out_sets[node_id] = new_out

                changed = True

    return result
