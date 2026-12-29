import ast
import operator
import re

from dataclasses import dataclass, field
from typing import List

from parsers.ir import IRProgram
from analyses.call_graph import build_call_graph


@dataclass
class ParameterPropagation:
    caller: str
    callee: str
    parameter: str
    argument: str
    resolved_value: str
    line: int

    def to_dict(self):
        return {
            "caller": self.caller,
            "callee": self.callee,
            "parameter": self.parameter,
            "argument": self.argument,
            "resolved_value": self.resolved_value,
            "line": self.line
        }


@dataclass
class ReturnPropagation:
    caller: str
    callee: str
    target_variable: str
    return_expression: str
    resolved_expression: str
    line: int

    def to_dict(self):
        return {
            "caller": self.caller,
            "callee": self.callee,
            "target_variable": self.target_variable,
            "return_expression": self.return_expression,
            "resolved_expression": self.resolved_expression,
            "line": self.line
        }


@dataclass
class InterproceduralResult:
    parameter_propagations: List[ParameterPropagation] = field(
        default_factory=list
    )
    return_propagations: List[ReturnPropagation] = field(
        default_factory=list
    )

    def to_dict(self):
        return {
            "parameter_propagations": [
                item.to_dict()
                for item in self.parameter_propagations
            ],
            "return_propagations": [
                item.to_dict()
                for item in self.return_propagations
            ]
        }


def safe_evaluate(expression):
    binary_operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod
    }

    comparisons = {
        ast.Gt: operator.gt,
        ast.Lt: operator.lt,
        ast.GtE: operator.ge,
        ast.LtE: operator.le,
        ast.Eq: operator.eq,
        ast.NotEq: operator.ne
    }

    def evaluate(node):
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float, bool)):
                return node.value

        elif isinstance(node, ast.BinOp):
            operation = binary_operators.get(type(node.op))

            if operation:
                return operation(
                    evaluate(node.left),
                    evaluate(node.right)
                )

        elif isinstance(node, ast.Compare):
            left = evaluate(node.left)

            for operation_node, comparator in zip(
                node.ops,
                node.comparators
            ):
                operation = comparisons.get(type(operation_node))

                if operation is None:
                    raise ValueError("Unsupported comparison")

                right = evaluate(comparator)

                if not operation(left, right):
                    return False

                left = right

            return True

        elif isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.USub):
                return -evaluate(node.operand)

            if isinstance(node.op, ast.UAdd):
                return +evaluate(node.operand)

            if isinstance(node.op, ast.Not):
                return not evaluate(node.operand)

        raise ValueError("Unsupported expression")

    try:
        return evaluate(ast.parse(expression, mode="eval").body)
    except (
        ValueError,
        TypeError,
        SyntaxError,
        ZeroDivisionError
    ):
        return None


def simplify_expression(expression):
    value = safe_evaluate(expression)

    if value is None:
        return expression

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    return str(value)


def resolve_value(expression, environment):
    expression = expression.strip()

    for variable in sorted(environment, key=len, reverse=True):
        expression = re.sub(
            r"\b" + re.escape(variable) + r"\b",
            "(" + str(environment[variable]) + ")",
            expression
        )

    return simplify_expression(expression)


def get_assignment(statement):
    code = statement.code.strip().rstrip(";")

    declaration = re.match(
        r"^(?:[A-Za-z_]\w*(?:\s*[*&])?\s+)+"
        r"([A-Za-z_]\w*)\s*=\s*(.+)$",
        code
    )

    assignment = re.match(
        r"^([A-Za-z_]\w*)\s*=\s*(.+)$",
        code
    )

    return declaration or assignment


class InterproceduralAnalyzer:

    BREAK_SIGNAL = "__BREAK__"
    CONTINUE_SIGNAL = "__CONTINUE__"

    def __init__(self, program):
        self.program = program

        self.functions = {
            function.name: function
            for function in program.functions
        }

        self.result = InterproceduralResult()
        self.call_graph = build_call_graph(program)

        self.max_call_depth = 20
        self.max_loop_iterations = 1000

    def split_arguments(self, arguments_text):
        arguments = []
        current = []
        depth = 0

        for character in arguments_text:
            if character == "(":
                depth += 1
            elif character == ")":
                depth -= 1
            elif character == "," and depth == 0:
                arguments.append("".join(current).strip())
                current = []
                continue

            current.append(character)

        remaining = "".join(current).strip()

        if remaining:
            arguments.append(remaining)

        return arguments

    def find_innermost_call(self, expression):
        pattern = re.compile(r"\b([A-Za-z_]\w*)\s*\(")

        for match in pattern.finditer(expression):
            function_name = match.group(1)

            if function_name not in self.functions:
                continue

            opening = expression.find("(", match.start())
            depth = 0

            for index in range(opening, len(expression)):
                if expression[index] == "(":
                    depth += 1

                elif expression[index] == ")":
                    depth -= 1

                    if depth == 0:
                        return (
                            match.start(),
                            index + 1,
                            function_name,
                            expression[opening + 1:index]
                        )

        return None

    def resolve_expression(
        self,
        expression,
        environment,
        current_function,
        depth,
        target_variable=None,
        call_lines=None
    ):
        expression = expression.strip()
        call_lines = call_lines or {}

        while True:
            call = self.find_innermost_call(expression)

            if call is None:
                break

            start, end, function_name, arguments_text = call

            arguments = []

            for argument in self.split_arguments(arguments_text):
                resolved_argument = self.resolve_expression(
                    argument,
                    environment,
                    current_function,
                    depth
                )
                arguments.append(resolved_argument)

            line = call_lines.get(function_name, 0)

            return_value, actual_return_expression = (
                self.execute_function(
                    function_name,
                    arguments,
                    current_function,
                    line,
                    depth + 1
                )
            )

            if return_value is None:
                return expression

            self.result.return_propagations.append(
                ReturnPropagation(
                    caller=current_function,
                    callee=function_name,
                    target_variable=target_variable or "",
                    return_expression=actual_return_expression or "",
                    resolved_expression=str(return_value),
                    line=line
                )
            )

            expression = (
                expression[:start]
                + "(" + str(return_value) + ")"
                + expression[end:]
            )

        return resolve_value(expression, environment)

    def execute_assignment(
        self,
        statement,
        environment,
        function_name,
        depth
    ):
        assignment = get_assignment(statement)

        if not assignment:
            return

        variable = assignment.group(1)
        expression = assignment.group(2).strip()

        call_lines = {
            call.function_name: call.line
            for call in statement.call_details
        }

        value = self.resolve_expression(
            expression,
            environment,
            function_name,
            depth,
            target_variable=variable,
            call_lines=call_lines
        )

        environment[variable] = value

    def execute_increment(self, statement, environment, function_name, depth):
        if statement is None:
            return

        code = statement.code.strip().rstrip(";")

        match = re.match(
            r"^(\+\+|--)?([A-Za-z_]\w*)(\+\+|--)?$",
            code
        )

        if match:
            variable = match.group(2)
            operation = match.group(1) or match.group(3)

            if variable not in environment:
                return

            value = safe_evaluate(str(environment[variable]))

            if value is None:
                return

            if operation == "++":
                environment[variable] = str(value + 1)

            elif operation == "--":
                environment[variable] = str(value - 1)

            return

        assignment = get_assignment(statement)

        if assignment:
            self.execute_assignment(
                statement,
                environment,
                function_name,
                depth
            )

    def execute_statements(
        self,
        statements,
        environment,
        function_name,
        depth
    ):
        for statement in statements:

            if statement.type == "break":
                return None, self.BREAK_SIGNAL

            if statement.type == "continue":
                return None, self.CONTINUE_SIGNAL

            if statement.type == "if":
                condition = self.resolve_expression(
                    statement.expression or "",
                    environment,
                    function_name,
                    depth
                )

                condition_value = safe_evaluate(condition)

                if condition_value is None:
                    return None, None

                selected_body = (
                    statement.then_body
                    if condition_value
                    else statement.else_body
                )

                returned_value, return_expression = (
                    self.execute_statements(
                        selected_body,
                        environment,
                        function_name,
                        depth
                    )
                )

                if return_expression in (
                    self.BREAK_SIGNAL,
                    self.CONTINUE_SIGNAL
                ):
                    return None, return_expression

                if returned_value is not None:
                    return returned_value, return_expression

                continue

            if statement.type == "switch":
                switch_value = self.resolve_expression(
                    statement.expression or "",
                    environment,
                    function_name,
                    depth
                )

                selected_index = None
                default_index = None

                for index, case in enumerate(statement.cases):
                    if case.is_default:
                        default_index = index
                        continue

                    labels = case.labels or [case.value]

                    for label in labels:
                        resolved_label = self.resolve_expression(
                            label,
                            environment,
                            function_name,
                            depth
                        )

                        if str(switch_value) == str(resolved_label):
                            selected_index = index
                            break

                    if selected_index is not None:
                        break

                if selected_index is None:
                    selected_index = default_index

                if selected_index is not None:
                    for case in statement.cases[selected_index:]:
                        returned_value, return_expression = (
                            self.execute_statements(
                                case.body,
                                environment,
                                function_name,
                                depth
                            )
                        )

                        if return_expression == self.BREAK_SIGNAL:
                            break

                        if return_expression == self.CONTINUE_SIGNAL:
                            return None, self.CONTINUE_SIGNAL

                        if returned_value is not None:
                            return returned_value, return_expression

                continue

            if statement.type == "while":
                iteration = 0

                while iteration < self.max_loop_iterations:
                    condition = self.resolve_expression(
                        statement.expression or "",
                        environment,
                        function_name,
                        depth
                    )

                    condition_value = safe_evaluate(condition)

                    if condition_value is None:
                        return None, None

                    if not condition_value:
                        break

                    returned_value, return_expression = (
                        self.execute_statements(
                            statement.loop_body,
                            environment,
                            function_name,
                            depth
                        )
                    )

                    if return_expression == self.BREAK_SIGNAL:
                        break

                    if return_expression == self.CONTINUE_SIGNAL:
                        iteration += 1
                        continue

                    if returned_value is not None:
                        return returned_value, return_expression

                    iteration += 1

                continue

            if statement.type == "for":
                if statement.init_statement:
                    self.execute_assignment(
                        statement.init_statement,
                        environment,
                        function_name,
                        depth
                    )

                iteration = 0

                while iteration < self.max_loop_iterations:
                    condition = self.resolve_expression(
                        statement.expression or "",
                        environment,
                        function_name,
                        depth
                    )

                    condition_value = (
                        True if not condition.strip()
                        else safe_evaluate(condition)
                    )

                    if condition_value is None:
                        return None, None

                    if not condition_value:
                        break

                    returned_value, return_expression = (
                        self.execute_statements(
                            statement.loop_body,
                            environment,
                            function_name,
                            depth
                        )
                    )

                    if return_expression == self.BREAK_SIGNAL:
                        break

                    if returned_value is not None and return_expression != self.CONTINUE_SIGNAL:
                        return returned_value, return_expression

                    self.execute_increment(
                        statement.increment_statement,
                        environment,
                        function_name,
                        depth
                    )

                    iteration += 1

                continue

            if statement.type == "do_while":
                iteration = 0

                while iteration < self.max_loop_iterations:
                    returned_value, return_expression = (
                        self.execute_statements(
                            statement.loop_body,
                            environment,
                            function_name,
                            depth
                        )
                    )

                    if return_expression == self.BREAK_SIGNAL:
                        break

                    if returned_value is not None and return_expression != self.CONTINUE_SIGNAL:
                        return returned_value, return_expression

                    condition = self.resolve_expression(
                        statement.expression or "",
                        environment,
                        function_name,
                        depth
                    )

                    condition_value = safe_evaluate(condition)

                    if condition_value is None:
                        return None, None

                    if not condition_value:
                        break

                    iteration += 1

                continue

            if statement.type == "return":
                expression = statement.code.replace(
                    "return", "", 1
                ).strip().rstrip(";")

                resolved_expression = self.resolve_expression(
                    expression,
                    environment,
                    function_name,
                    depth
                )

                return resolved_expression, expression

            if statement.type == "assignment":
                self.execute_increment(statement, environment, function_name, depth)
            else:
                self.execute_assignment(
                    statement,
                    environment,
                    function_name,
                    depth
                )

        return None, None

    def execute_function(
        self,
        function_name,
        arguments,
        caller=None,
        line=0,
        depth=0
    ):
        if depth > self.max_call_depth:
            return None, None

        function = self.functions.get(function_name)

        if function is None:
            return None, None

        environment = {}

        for parameter, argument in zip(
            function.parameters,
            arguments
        ):
            environment[parameter.name] = argument

            if caller is not None:
                self.result.parameter_propagations.append(
                    ParameterPropagation(
                        caller=caller,
                        callee=function_name,
                        parameter=parameter.name,
                        argument=argument,
                        resolved_value=argument,
                        line=line
                    )
                )

        return self.execute_statements(
            function.statements,
            environment,
            function_name,
            depth
        )

    def analyze(self):
        if "main" in self.functions:
            self.execute_function(
                "main",
                [],
                depth=0
            )

        return self.result


def analyze_interprocedural(program: IRProgram):
    return InterproceduralAnalyzer(program).analyze()


def analyze_parameter_propagation(program: IRProgram):
    return analyze_interprocedural(program)
