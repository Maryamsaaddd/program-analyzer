from dataclasses import dataclass, field
from typing import List, Optional

from parsers.ir import IRFunction, IRStatement


@dataclass
class CFGNode:
    id: int
    type: str
    statement: Optional[IRStatement] = None
    label: str = ""

    def to_dict(self):
        return {
            "id": self.id,
            "type": self.type,
            "label": self.label,
            "statement": (
                self.statement.to_dict()
                if self.statement else None
            )
        }


@dataclass
class CFGEdge:
    source: int
    target: int
    label: str = ""

    def to_dict(self):
        return {
            "source": self.source,
            "target": self.target,
            "label": self.label
        }


@dataclass
class ControlFlowGraph:
    function_name: str
    nodes: List[CFGNode] = field(default_factory=list)
    edges: List[CFGEdge] = field(default_factory=list)

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "nodes": [node.to_dict() for node in self.nodes],
            "edges": [edge.to_dict() for edge in self.edges]
        }


def build_cfg(function: IRFunction):
    cfg = ControlFlowGraph(function_name=function.name)
    next_id = 0

    def create_node(node_type, statement=None, label=""):
        nonlocal next_id

        node = CFGNode(
            id=next_id,
            type=node_type,
            statement=statement,
            label=label
        )

        cfg.nodes.append(node)
        next_id += 1

        return node.id

    def add_edge(source, target, label=""):
        cfg.edges.append(
            CFGEdge(
                source=source,
                target=target,
                label=label
            )
        )

    exit_id = create_node(
        node_type="exit",
        label="EXIT"
    )

    def build_sequence(
        statements,
        next_node,
        break_target=None,
        continue_target=None
    ):
        current_next = next_node

        for statement in reversed(statements):

            # Nested lexical blocks are traversed transparently.
            if statement.type == "block":
                current_next = build_sequence(
                    statement.block_body,
                    current_next,
                    break_target,
                    continue_target
                )

            elif statement.type == "if":
                condition_id = create_node(
                    node_type="if",
                    statement=statement,
                    label=statement.expression or statement.code
                )

                true_entry = (
                    build_sequence(
                        statement.then_body,
                        current_next,
                        break_target,
                        continue_target
                    )
                    if statement.then_body
                    else current_next
                )

                false_entry = (
                    build_sequence(
                        statement.else_body,
                        current_next,
                        break_target,
                        continue_target
                    )
                    if statement.else_body
                    else current_next
                )

                add_edge(condition_id, true_entry, "TRUE")
                add_edge(condition_id, false_entry, "FALSE")

                current_next = condition_id

            elif statement.type == "while":
                condition_id = create_node(
                    node_type="while",
                    statement=statement,
                    label=statement.expression or statement.code
                )

                body_entry = (
                    build_sequence(
                        statement.loop_body,
                        condition_id,
                        current_next,
                        condition_id
                    )
                    if statement.loop_body
                    else condition_id
                )

                add_edge(condition_id, body_entry, "TRUE")
                add_edge(condition_id, current_next, "FALSE")

                current_next = condition_id

            elif statement.type == "for":
                condition_id = create_node(
                    node_type="for",
                    statement=statement,
                    label=statement.expression or "true"
                )

                increment_id = None

                if statement.increment_statement:
                    increment_id = create_node(
                        node_type=statement.increment_statement.type,
                        statement=statement.increment_statement,
                        label=statement.increment_statement.code
                    )

                    add_edge(increment_id, condition_id)

                body_next = (
                    increment_id
                    if increment_id is not None
                    else condition_id
                )

                body_entry = (
                    build_sequence(
                        statement.loop_body,
                        body_next,
                        current_next,
                        body_next
                    )
                    if statement.loop_body
                    else body_next
                )

                add_edge(condition_id, body_entry, "TRUE")
                add_edge(condition_id, current_next, "FALSE")

                if statement.init_statement:
                    init_id = create_node(
                        node_type=statement.init_statement.type,
                        statement=statement.init_statement,
                        label=statement.init_statement.code
                    )

                    add_edge(init_id, condition_id)
                    current_next = init_id
                else:
                    current_next = condition_id

            elif statement.type == "do_while":
                condition_id = create_node(
                    node_type="do_while",
                    statement=statement,
                    label=statement.expression or statement.code
                )

                body_entry = (
                    build_sequence(
                        statement.loop_body,
                        condition_id,
                        current_next,
                        condition_id
                    )
                    if statement.loop_body
                    else condition_id
                )

                add_edge(condition_id, body_entry, "TRUE")
                add_edge(condition_id, current_next, "FALSE")

                current_next = body_entry

            elif statement.type == "switch":
                switch_id = create_node(
                    node_type="switch",
                    statement=statement,
                    label=statement.expression or statement.code
                )

                branches = list(statement.cases)

                # Backward compatibility with the previous IR format.
                if (
                    statement.default_body
                    and not any(
                        branch.is_default
                        for branch in branches
                    )
                ):
                    from parsers.ir import IRCase

                    branches.append(
                        IRCase(
                            value="default",
                            line=statement.line,
                            body=statement.default_body,
                            is_default=True
                        )
                    )

                branch_entries = [None] * len(branches)
                next_branch_entry = current_next

                # Build branches in reverse order to preserve fall-through.
                for index in range(len(branches) - 1, -1, -1):
                    branch = branches[index]

                    branch_entry = (
                        build_sequence(
                            branch.body,
                            next_branch_entry,
                            current_next,
                            continue_target
                        )
                        if branch.body
                        else next_branch_entry
                    )

                    branch_entries[index] = branch_entry
                    next_branch_entry = branch_entry

                # Add dispatch edges in the original source order.
                has_default = False

                for index, branch in enumerate(branches):
                    if branch.is_default:
                        add_edge(
                            switch_id,
                            branch_entries[index],
                            "DEFAULT"
                        )
                        has_default = True

                    else:
                        labels = branch.labels or [branch.value]

                        for case_label in labels:
                            add_edge(
                                switch_id,
                                branch_entries[index],
                                "CASE " + case_label
                            )

                # If no default exists, unmatched values exit the switch.
                if not has_default:
                    add_edge(
                        switch_id,
                        current_next,
                        "DEFAULT"
                    )

                current_next = switch_id

            elif statement.type == "break":
                break_id = create_node(
                    node_type="break",
                    statement=statement,
                    label=statement.code
                )

                target = (
                    break_target
                    if break_target is not None
                    else exit_id
                )

                add_edge(break_id, target)
                current_next = break_id

            elif statement.type == "continue":
                continue_id = create_node(
                    node_type="continue",
                    statement=statement,
                    label=statement.code
                )

                target = (
                    continue_target
                    if continue_target is not None
                    else exit_id
                )

                add_edge(continue_id, target)
                current_next = continue_id

            else:
                node_id = create_node(
                    node_type=statement.type,
                    statement=statement,
                    label=statement.code
                )

                if statement.type == "return":
                    add_edge(node_id, exit_id)
                else:
                    add_edge(node_id, current_next)

                current_next = node_id

        return current_next

    entry_id = create_node(
        node_type="entry",
        label="ENTRY"
    )

    first_node = build_sequence(
        function.statements,
        exit_id
    )

    add_edge(entry_id, first_node)

    return cfg
