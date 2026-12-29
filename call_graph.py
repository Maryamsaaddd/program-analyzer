from dataclasses import dataclass, field
from typing import List

from parsers.ir import IRProgram, IRStatement


@dataclass
class CallGraphNode:
    function_name: str
    return_type: str
    parameters: List[str] = field(default_factory=list)

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "return_type": self.return_type,
            "parameters": self.parameters
        }


@dataclass
class CallGraphEdge:
    caller: str
    callee: str
    arguments: List[str] = field(default_factory=list)
    parameter_mapping: dict = field(default_factory=dict)
    line: int = 0

    def to_dict(self):
        return {
            "caller": self.caller,
            "callee": self.callee,
            "arguments": self.arguments,
            "parameter_mapping": self.parameter_mapping,
            "line": self.line
        }


@dataclass
class CallGraph:
    nodes: List[CallGraphNode] = field(default_factory=list)
    edges: List[CallGraphEdge] = field(default_factory=list)

    def to_dict(self):
        return {
            "nodes": [
                node.to_dict()
                for node in self.nodes
            ],
            "edges": [
                edge.to_dict()
                for edge in self.edges
            ]
        }


def get_all_statements(statements):
    for statement in statements:
        yield statement

        nested_statements = []

        nested_statements.extend(statement.then_body)
        nested_statements.extend(statement.else_body)
        nested_statements.extend(statement.loop_body)
        nested_statements.extend(statement.default_body)

        if statement.init_statement:
            nested_statements.append(statement.init_statement)

        if statement.increment_statement:
            nested_statements.append(statement.increment_statement)

        for case in statement.cases:
            nested_statements.extend(case.body)

        yield from get_all_statements(nested_statements)


def build_call_graph(program: IRProgram):
    graph = CallGraph()

    function_map = {
        function.name: function
        for function in program.functions
    }

    for function in program.functions:
        graph.nodes.append(
            CallGraphNode(
                function_name=function.name,
                return_type=function.return_type,
                parameters=[
                    parameter.name
                    for parameter in function.parameters
                ]
            )
        )

    for function in program.functions:
        for statement in get_all_statements(function.statements):

            for call in statement.call_details:
                if call.function_name not in function_map:
                    continue

                callee = function_map[call.function_name]

                parameter_mapping = {
                    parameter.name: argument
                    for parameter, argument in zip(
                        callee.parameters,
                        call.arguments
                    )
                }

                graph.edges.append(
                    CallGraphEdge(
                        caller=function.name,
                        callee=call.function_name,
                        arguments=call.arguments,
                        parameter_mapping=parameter_mapping,
                        line=call.line
                    )
                )

    return graph
