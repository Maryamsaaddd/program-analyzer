import javalang

from parsers.ir import (
    IRStatement,
    IRFunction,
    IRProgram,
    IRCase,
    IRParameter,
    IRFunctionCall
)


class JavaSource:
    def __init__(self, source):
        self.lines = source.splitlines()
        self.tokens = list(javalang.tokenizer.tokenize(source))
        self.used_switch_tokens = set()

    def get(self, node):
        line = node_line(node)

        if not line or line > len(self.lines):
            return java_code(node)

        return self.lines[line - 1].strip()

    def find_switch_case_lines(self, switch_statement):
        switch_line = node_line(switch_statement)
        switch_index = None

        for index, token in enumerate(self.tokens):
            if (
                token.value == "switch"
                and token.position.line == switch_line
                and index not in self.used_switch_tokens
            ):
                switch_index = index
                break

        if switch_index is None:
            return []

        self.used_switch_tokens.add(switch_index)

        opening_brace = None

        for index in range(switch_index + 1, len(self.tokens)):
            if self.tokens[index].value == "{":
                opening_brace = index
                break

        if opening_brace is None:
            return []

        case_lines = []
        brace_depth = 1

        for token in self.tokens[opening_brace + 1:]:
            value = token.value

            if value == "{":
                brace_depth += 1

            elif value == "}":
                brace_depth -= 1

                if brace_depth == 0:
                    break

            elif brace_depth == 1 and value in ("case", "default"):
                case_lines.append(token.position.line)

        return case_lines


def node_line(node):
    position = getattr(node, "position", None)
    return position.line if position else 0


def java_code(node):
    """Convert common javalang AST nodes into readable Java expressions."""

    if node is None:
        return ""

    if isinstance(node, list):
        return ", ".join(java_code(item) for item in node)

    if isinstance(node, str):
        return node

    if isinstance(node, (int, float, bool)):
        return str(node)

    if isinstance(node, javalang.tree.Literal):
        return str(node.value)

    if isinstance(node, javalang.tree.MemberReference):
        prefix = "".join(node.prefix_operators or [])
        postfix = "".join(node.postfix_operators or [])

        name = (
            node.qualifier + "." + node.member
            if node.qualifier
            else node.member
        )

        for selector in node.selectors or []:
            name += java_code(selector)

        return prefix + name + postfix

    if isinstance(node, javalang.tree.BinaryOperation):
        return (
            java_code(node.operandl)
            + " " + node.operator + " "
            + java_code(node.operandr)
        )

    if isinstance(node, javalang.tree.Assignment):
        return (
            java_code(node.expressionl)
            + " " + node.type + " "
            + java_code(node.value)
        )

    if isinstance(node, javalang.tree.MethodInvocation):
        qualifier = (node.qualifier + ".") if node.qualifier else ""
        arguments = ", ".join(
            java_code(arg) for arg in (node.arguments or [])
        )

        result = qualifier + node.member + "(" + arguments + ")"

        for selector in node.selectors or []:
            result += java_code(selector)

        return result

    if isinstance(node, javalang.tree.SuperMethodInvocation):
        arguments = ", ".join(
            java_code(arg) for arg in (node.arguments or [])
        )
        return "super." + node.member + "(" + arguments + ")"

    if isinstance(node, javalang.tree.ClassCreator):
        arguments = ", ".join(
            java_code(arg) for arg in (node.arguments or [])
        )
        return "new " + java_code(node.type) + "(" + arguments + ")"

    if isinstance(node, javalang.tree.ArrayCreator):
        dimensions = "".join(
            "[" + java_code(dimension) + "]"
            for dimension in (node.dimensions or [])
        )
        return "new " + java_code(node.type) + dimensions

    if isinstance(node, javalang.tree.Cast):
        return "(" + java_code(node.type) + ") " + java_code(node.expression)

    if isinstance(node, javalang.tree.TernaryExpression):
        return (
            java_code(node.condition)
            + " ? " + java_code(node.if_true)
            + " : " + java_code(node.if_false)
        )

    if isinstance(node, javalang.tree.This):
        return "this"

    if isinstance(node, javalang.tree.SuperMemberReference):
        return "super." + node.member

    if isinstance(node, javalang.tree.ArraySelector):
        return "[" + java_code(node.index) + "]"

    if isinstance(node, javalang.tree.ClassReference):
        return java_code(node.type) + ".class"

    if isinstance(node, javalang.tree.BasicType):
        return node.name

    if isinstance(node, javalang.tree.ReferenceType):
        result = node.name

        if node.arguments:
            result += "<" + ", ".join(
                java_code(argument) for argument in node.arguments
            ) + ">"

        if node.sub_type:
            result += "." + java_code(node.sub_type)

        return result

    if isinstance(node, javalang.tree.TypeArgument):
        return java_code(node.type) if node.type else "?"

    if isinstance(node, javalang.tree.VariableDeclaration):
        declaration_type = java_code(node.type)
        declarators = []

        for declarator in node.declarators:
            item = declarator.name

            if declarator.initializer is not None:
                item += " = " + java_code(declarator.initializer)

            declarators.append(item)

        return declaration_type + " " + ", ".join(declarators)

    if isinstance(node, javalang.tree.FormalParameter):
        return java_code(node.type) + " " + node.name

    if isinstance(node, javalang.tree.MethodReference):
        return java_code(node.expression) + "::" + node.method

    if isinstance(node, javalang.tree.LambdaExpression):
        parameters = ", ".join(
            java_code(parameter) for parameter in (node.parameters or [])
        )
        return "(" + parameters + ") -> " + java_code(node.body)

    if isinstance(node, javalang.tree.Expression):
        return str(node)

    return str(node)


def node_code(node):
    return java_code(node)


def get_references(node):
    """
    Collect variable references from a Java AST expression.

    Method-call receivers such as second.getName() are included.
    """

    references = set()

    def visit(current):
        if current is None:
            return

        if isinstance(current, list):
            for item in current:
                visit(item)
            return

        if not isinstance(current, javalang.tree.Node):
            return

        if isinstance(current, javalang.tree.MemberReference):
            if current.member:
                references.add(current.member)

        if isinstance(current, javalang.tree.MethodInvocation):
            qualifier = (current.qualifier or "").strip()

            if (
                qualifier
                and "." not in qualifier
                and qualifier.isidentifier()
                and qualifier[0].islower()
                and qualifier not in ("this", "super")
            ):
                references.add(qualifier)

            elif qualifier and "." in qualifier:
                root = qualifier.split(".", 1)[0]

                if (
                    root.isidentifier()
                    and root[0].islower()
                    and root not in ("this", "super")
                ):
                    references.add(root)

        for child in current.children:
            visit(child)

    visit(node)
    return references


def get_function_calls(node):
    calls = []

    def visit(current):
        if current is None:
            return

        if isinstance(current, list):
            for item in current:
                visit(item)
            return

        if not isinstance(current, javalang.tree.Node):
            return

        if isinstance(current, javalang.tree.MethodInvocation):
            calls.append(
                IRFunctionCall(
                    function_name=current.member,
                    arguments=[
                        java_code(argument)
                        for argument in (current.arguments or [])
                    ],
                    line=node_line(current)
                )
            )

        for child in current.children:
            visit(child)

    visit(node)
    return calls


def get_variable_declarators(declaration):
    definitions = []
    uses = []
    uninitialized = []

    for declarator in declaration.declarators:
        definitions.append(declarator.name)

        if declarator.initializer is None:
            uninitialized.append(declarator.name)
        else:
            uses.extend(get_references(declarator.initializer))

    return definitions, sorted(set(uses)), uninitialized


def get_variable_types(declaration):
    """
    Return a mapping from each declared variable to its Java type.

    Array dimensions declared after a variable name are included.
    For example:
        int[] values;
        int values[];
    Both produce: {"values": "int[]"}
    """

    base_type = java_code(declaration.type)
    declaration_dimensions = (
        getattr(declaration.type, "dimensions", None) or []
    )

    variable_types = {}

    for declarator in declaration.declarators:
        declarator_dimensions = (
            getattr(declarator, "dimensions", None) or []
        )

        total_dimensions = (
            len(declaration_dimensions)
            + len(declarator_dimensions)
        )

        variable_types[declarator.name] = (
            base_type + "[]" * total_dimensions
        )

    return variable_types


def get_assignment_definitions(expression):
    definitions = set()

    if isinstance(expression, javalang.tree.Assignment):
        left = expression.expressionl

        if isinstance(left, javalang.tree.MemberReference):
            definitions.add(left.member)

    return definitions


def parse_expression_statement(statement, source):
    expression = statement.expression
    code = source.get(statement)

    definitions = set()
    uses = set()
    operation_kind = None
    is_builtin_operation = False

    if isinstance(expression, javalang.tree.Assignment):
        left = expression.expressionl
        right = expression.value

        definitions.update(get_assignment_definitions(expression))
        uses.update(get_references(right))

        if expression.type != "=":
            uses.update(get_references(left))

        statement_type = "assignment"

    else:
        statement_type = (
            "function_call"
            if isinstance(expression, javalang.tree.MethodInvocation)
            else "expression"
        )

        uses.update(get_references(expression))

    if isinstance(expression, javalang.tree.MemberReference):
        if (
            "++" in expression.prefix_operators
            or "++" in expression.postfix_operators
        ):
            operation_kind = "increment"

        elif (
            "--" in expression.prefix_operators
            or "--" in expression.postfix_operators
        ):
            operation_kind = "decrement"

        if operation_kind:
            definitions.add(expression.member)
            uses.add(expression.member)
            statement_type = "assignment"
            is_builtin_operation = True

    calls = get_function_calls(expression)

    return IRStatement(
        line=node_line(statement),
        type=statement_type,
        code=code,
        definitions=sorted(definitions),
        uses=sorted(uses),
        function_calls=[call.function_name for call in calls],
        call_details=calls,
        expression=code,
        operation_kind=operation_kind,
        is_builtin_operation=is_builtin_operation
    )


def parse_statement(statement, source):
    if statement is None:
        return []

    if isinstance(statement, list):
        result = []

        for item in statement:
            result.extend(parse_statement(item, source))

        return result

    if isinstance(statement, javalang.tree.BlockStatement):
        return [
            IRStatement(
                line=node_line(statement),
                type="block",
                code=source.get(statement),
                block_body=parse_statement(statement.statements, source)
            )
        ]

    if isinstance(statement, javalang.tree.LocalVariableDeclaration):
        definitions, uses, uninitialized = get_variable_declarators(statement)
        calls = get_function_calls(statement)

        return [
            IRStatement(
                line=node_line(statement),
                type="declaration",
                code=source.get(statement),
                definitions=definitions,
                uses=uses,
                function_calls=[call.function_name for call in calls],
                call_details=calls,
                uninitialized_definitions=uninitialized,
                variable_types=get_variable_types(statement),
                expression=source.get(statement)
            )
        ]

    if isinstance(statement, javalang.tree.StatementExpression):
        return [parse_expression_statement(statement, source)]

    if isinstance(statement, javalang.tree.IfStatement):
        condition = statement.condition
        calls = get_function_calls(condition)

        return [
            IRStatement(
                line=node_line(statement),
                type="if",
                code=source.get(statement),
                uses=sorted(get_references(condition)),
                function_calls=[call.function_name for call in calls],
                call_details=calls,
                expression=java_code(condition),
                then_body=parse_statement(statement.then_statement, source),
                else_body=parse_statement(statement.else_statement, source)
            )
        ]

    if isinstance(statement, javalang.tree.WhileStatement):
        condition = statement.condition
        calls = get_function_calls(condition)

        return [
            IRStatement(
                line=node_line(statement),
                type="while",
                code=source.get(statement),
                uses=sorted(get_references(condition)),
                function_calls=[call.function_name for call in calls],
                call_details=calls,
                expression=java_code(condition),
                loop_body=parse_statement(statement.body, source)
            )
        ]

    if isinstance(statement, javalang.tree.DoStatement):
        condition = statement.condition
        calls = get_function_calls(condition)

        return [
            IRStatement(
                line=node_line(statement),
                type="do_while",
                code=source.get(statement),
                uses=sorted(get_references(condition)),
                function_calls=[call.function_name for call in calls],
                call_details=calls,
                expression=java_code(condition),
                loop_body=parse_statement(statement.body, source)
            )
        ]

    if isinstance(statement, javalang.tree.ForStatement):
        control = statement.control
        init_statement = None
        increment_statement = None
        condition = None

        if isinstance(control, javalang.tree.ForControl):
            if control.init is not None:
                if isinstance(control.init, javalang.tree.VariableDeclaration):
                    definitions, uses, uninitialized = get_variable_declarators(
                        control.init
                    )

                    init_statement = IRStatement(
                        line=node_line(statement),
                        type="declaration",
                        code=java_code(control.init) + ";",
                        definitions=definitions,
                        uses=uses,
                        uninitialized_definitions=uninitialized,
                        variable_types=get_variable_types(control.init)
                    )

                else:
                    init = (
                        control.init[0]
                        if isinstance(control.init, list)
                        else control.init
                    )

                    init_statement = IRStatement(
                        line=node_line(statement),
                        type="assignment",
                        code=java_code(init) + ";",
                        definitions=sorted(get_assignment_definitions(init)),
                        uses=sorted(get_references(init))
                    )

            condition = control.condition

            if control.update:
                update = control.update[0]
                update_definitions = set()
                update_uses = get_references(update)
                operation_kind = None

                if isinstance(update, javalang.tree.MemberReference):
                    update_definitions.add(update.member)

                    if (
                        "++" in update.prefix_operators
                        or "++" in update.postfix_operators
                    ):
                        operation_kind = "increment"

                    elif (
                        "--" in update.prefix_operators
                        or "--" in update.postfix_operators
                    ):
                        operation_kind = "decrement"

                else:
                    update_definitions.update(
                        get_assignment_definitions(update)
                    )

                increment_statement = IRStatement(
                    line=node_line(statement),
                    type="assignment",
                    code=java_code(update),
                    definitions=sorted(update_definitions),
                    uses=sorted(update_uses),
                    operation_kind=operation_kind,
                    is_builtin_operation=operation_kind is not None
                )

        calls = get_function_calls(condition)

        return [
            IRStatement(
                line=node_line(statement),
                type="for",
                code=source.get(statement),
                uses=sorted(get_references(condition)),
                function_calls=[call.function_name for call in calls],
                call_details=calls,
                expression=java_code(condition) if condition else "true",
                init_statement=init_statement,
                increment_statement=increment_statement,
                loop_body=parse_statement(statement.body, source)
            )
        ]

    if isinstance(statement, javalang.tree.ReturnStatement):
        calls = get_function_calls(statement.expression)

        return [
            IRStatement(
                line=node_line(statement),
                type="return",
                code=source.get(statement),
                uses=sorted(get_references(statement.expression)),
                function_calls=[call.function_name for call in calls],
                call_details=calls,
                expression=java_code(statement.expression)
            )
        ]

    if isinstance(statement, javalang.tree.BreakStatement):
        return [
            IRStatement(
                line=node_line(statement),
                type="break",
                code=source.get(statement)
            )
        ]

    if isinstance(statement, javalang.tree.ContinueStatement):
        return [
            IRStatement(
                line=node_line(statement),
                type="continue",
                code=source.get(statement)
            )
        ]

    if isinstance(statement, javalang.tree.ThrowStatement):
        return [
            IRStatement(
                line=node_line(statement),
                type="expression",
                code=source.get(statement),
                uses=sorted(get_references(statement.expression))
            )
        ]

    if isinstance(statement, javalang.tree.SwitchStatement):
        cases = []
        case_lines = source.find_switch_case_lines(statement)

        for case_index, case in enumerate(statement.cases):
            body = []

            for item in case.statements or []:
                body.extend(parse_statement(item, source))

            is_default = not case.case
            case_line = (
                case_lines[case_index]
                if case_index < len(case_lines)
                else 0
            )

            cases.append(
                IRCase(
                    value=java_code(case.case[0]) if case.case else "default",
                    line=case_line,
                    body=body,
                    labels=[
                        java_code(label) for label in (case.case or [])
                    ],
                    is_default=is_default
                )
            )

        return [
            IRStatement(
                line=node_line(statement),
                type="switch",
                code=source.get(statement),
                uses=sorted(get_references(statement.expression)),
                expression=java_code(statement.expression),
                cases=cases
            )
        ]

    if hasattr(statement, "statements"):
        return parse_statement(statement.statements, source)

    return [
        IRStatement(
            line=node_line(statement),
            type="expression",
            code=source.get(statement),
            uses=sorted(get_references(statement))
        )
    ]


def parse_java(file_path):
    """Parse Java source code into the common analyzer IR."""

    with open(file_path, "r", encoding="utf-8") as file:
        source_code = file.read()

    source = JavaSource(source_code)
    tree = javalang.parse.parse(source_code)

    functions = []

    for _, method in tree.filter(javalang.tree.MethodDeclaration):
        parameters = [
            IRParameter(
                name=parameter.name,
                type=java_code(parameter.type)
            )
            for parameter in (method.parameters or [])
        ]

        functions.append(
            IRFunction(
                name=method.name,
                statements=parse_statement(method.body or [], source),
                return_type=(
                    java_code(method.return_type)
                    if method.return_type
                    else "void"
                ),
                parameters=parameters
            )
        )

    return IRProgram(language="Java", functions=functions)
