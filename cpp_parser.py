import clang.cindex
from clang.cindex import CursorKind
import subprocess
import os

from parsers.ir import (
    IRStatement,
    IRFunction,
    IRProgram,
    IRCase,
    IRParameter,
    IRFunctionCall
)


def get_sdk_path():
    return subprocess.check_output(
        ["xcrun", "--show-sdk-path"],
        text=True
    ).strip()


def get_clang_resource_path():
    return subprocess.check_output(
        ["xcrun", "clang++", "-print-resource-dir"],
        text=True
    ).strip()


def get_source_code(cursor, source_bytes):
    start = cursor.extent.start.offset
    end = cursor.extent.end.offset

    return source_bytes[start:end].decode(
        "utf-8", errors="replace"
    ).strip()


def get_function_calls(cursor):
    calls = set()

    def visit(node):
        if node.kind == CursorKind.CALL_EXPR:
            name = node.spelling

            if not name and node.referenced:
                name = node.referenced.spelling

            if name and not name.startswith("operator"):
                calls.add(name)

        for child in node.get_children():
            visit(child)

    visit(cursor)
    return calls


def get_call_details(cursor, source_bytes):
    call_details = []

    def visit(node):
        if node.kind == CursorKind.CALL_EXPR:
            name = node.spelling

            if not name and node.referenced:
                name = node.referenced.spelling

            if name and not name.startswith("operator"):
                children = list(node.get_children())

                arguments = [
                    get_source_code(child, source_bytes)
                    for child in children[1:]
                ]

                call_details.append(
                    IRFunctionCall(
                        function_name=name,
                        arguments=arguments,
                        line=node.location.line
                    )
                )

        for child in node.get_children():
            visit(child)

    visit(cursor)
    return call_details


def get_references(cursor):
    references = set()

    def visit(node):
        if node.kind == CursorKind.DECL_REF_EXPR:
            if (
                node.spelling
                and not node.spelling.startswith("operator")
            ):
                references.add(node.spelling)

        for child in node.get_children():
            visit(child)

    visit(cursor)
    return references


def get_assignment_definitions(cursor):
    definitions = set()
    children = list(cursor.get_children())

    if children:
        lhs = children[0]

        if lhs.kind == CursorKind.DECL_REF_EXPR:
            definitions.add(lhs.spelling)

    return definitions


def extract_case_labels(cursor, source_bytes):
    labels = []
    current = cursor

    while current and current.kind == CursorKind.CASE_STMT:
        children = list(current.get_children())

        if not children:
            break

        labels.append(
            get_source_code(children[0], source_bytes)
        )

        if len(children) < 2:
            current = None
            break

        current = children[1]

    return labels, current


def parse_switch(cursor, source_bytes):
    children = list(cursor.get_children())

    condition = children[0] if children else None
    switch_body = children[1] if len(children) > 1 else None

    cases = []
    current_branch = None

    if switch_body:
        for child in switch_body.get_children():

            if child.kind == CursorKind.CASE_STMT:
                labels, case_statement = extract_case_labels(
                    child,
                    source_bytes
                )

                current_branch = IRCase(
                    value=labels[0] if labels else "",
                    line=child.location.line,
                    labels=labels,
                    body=[],
                    is_default=False
                )

                cases.append(current_branch)

                if case_statement:
                    if case_statement.kind == CursorKind.COMPOUND_STMT:
                        current_branch.body.extend(
                            extract_statements(
                                case_statement,
                                source_bytes
                            )
                        )
                    else:
                        current_branch.body.append(
                            parse_statement(
                                case_statement,
                                source_bytes
                            )
                        )

            elif child.kind == CursorKind.DEFAULT_STMT:
                default_children = list(child.get_children())

                current_branch = IRCase(
                    value="default",
                    line=child.location.line,
                    labels=[],
                    body=[],
                    is_default=True
                )

                cases.append(current_branch)

                for default_child in default_children:
                    if default_child.kind == CursorKind.COMPOUND_STMT:
                        current_branch.body.extend(
                            extract_statements(
                                default_child,
                                source_bytes
                            )
                        )
                    else:
                        current_branch.body.append(
                            parse_statement(
                                default_child,
                                source_bytes
                            )
                        )

            else:
                if current_branch is not None:
                    if child.kind == CursorKind.COMPOUND_STMT:
                        current_branch.body.extend(
                            extract_statements(
                                child,
                                source_bytes
                            )
                        )
                    else:
                        current_branch.body.append(
                            parse_statement(
                                child,
                                source_bytes
                            )
                        )

    return IRStatement(
        line=cursor.location.line,
        type="switch",
        code=get_source_code(cursor, source_bytes),
        uses=sorted(
            get_references(condition)
            if condition else []
        ),
        function_calls=sorted(
            get_function_calls(condition)
            if condition else []
        ),
        call_details=(
            get_call_details(condition, source_bytes)
            if condition else []
        ),
        expression=(
            get_source_code(condition, source_bytes)
            if condition else None
        ),
        cases=cases,
        default_body=[]
    )


def parse_statement(cursor, source_bytes):
    kind = cursor.kind
    code = get_source_code(cursor, source_bytes)
    line = cursor.location.line

    definitions = set()
    uses = set()
    function_calls = set()
    uninitialized_definitions = set()
    call_details = get_call_details(cursor, source_bytes)

    statement_type = "expression"
    children = list(cursor.get_children())

    operation_kind = None
    is_builtin_operation = False
    volatile_access = False

    function_calls.update(
        get_function_calls(cursor)
    )

    if kind == CursorKind.DECL_STMT:
        statement_type = "declaration"

        for child in children:
            if child.kind == CursorKind.VAR_DECL:
                definitions.add(child.spelling)

                initializers = list(child.get_children())

                if not initializers:
                    uninitialized_definitions.add(
                        child.spelling
                    )

                for initializer in initializers:
                    uses.update(
                        get_references(initializer)
                    )

    elif kind == CursorKind.BINARY_OPERATOR:
        tokens = [
            token.spelling
            for token in cursor.get_tokens()
        ]

        if "=" in tokens:
            statement_type = "assignment"

            definitions.update(
                get_assignment_definitions(cursor)
            )

            if len(children) > 1:
                uses.update(
                    get_references(children[1])
                )
        else:
            uses.update(
                get_references(cursor)
            )

    elif kind == CursorKind.UNARY_OPERATOR:
        tokens = [
            token.spelling
            for token in cursor.get_tokens()
        ]

        if "++" in tokens or "--" in tokens:
            statement_type = "assignment"

            operation_kind = (
                "increment" if "++" in tokens else "decrement"
            )

            # Clang represents built-in increment/decrement as
            # UNARY_OPERATOR. Overloaded operators use other AST kinds.
            is_builtin_operation = True

            uses.update(
                get_references(cursor)
            )

            if (
                children
                and children[0].kind == CursorKind.DECL_REF_EXPR
            ):
                operand = children[0]
                definitions.add(operand.spelling)

                referenced = operand.referenced

                if referenced:
                    try:
                        volatile_access = (
                            referenced.type.is_volatile_qualified()
                        )
                    except Exception:
                        volatile_access = True
            else:
                # Do not classify an operation as safe if its operand
                # cannot be identified reliably.
                volatile_access = True
        else:
            uses.update(
                get_references(cursor)
            )

    elif kind == CursorKind.IF_STMT:
        condition = children[0] if children else None

        if condition:
            uses.update(
                get_references(condition)
            )

            function_calls.update(
                get_function_calls(condition)
            )

        then_body = []
        else_body = []

        if len(children) > 1:
            then_body = extract_statements(
                children[1],
                source_bytes
            )

        if len(children) > 2:
            else_body = extract_statements(
                children[2],
                source_bytes
            )

        condition_calls = (
            get_call_details(condition, source_bytes)
            if condition else []
        )

        return IRStatement(
            line=line,
            type="if",
            code=code,
            uses=sorted(uses - function_calls),
            function_calls=sorted(function_calls),
            call_details=condition_calls,
            expression=(
                get_source_code(condition, source_bytes)
                if condition else None
            ),
            then_body=then_body,
            else_body=else_body
        )

    elif kind == CursorKind.WHILE_STMT:
        condition = children[0] if children else None

        if condition:
            uses.update(
                get_references(condition)
            )

            function_calls.update(
                get_function_calls(condition)
            )

        loop_body = []

        if len(children) > 1:
            loop_body = extract_statements(
                children[1],
                source_bytes
            )

        condition_calls = (
            get_call_details(condition, source_bytes)
            if condition else []
        )

        return IRStatement(
            line=line,
            type="while",
            code=code,
            uses=sorted(uses - function_calls),
            function_calls=sorted(function_calls),
            call_details=condition_calls,
            expression=(
                get_source_code(condition, source_bytes)
                if condition else None
            ),
            loop_body=loop_body
        )

    elif kind == CursorKind.DO_STMT:
        loop_body = []
        condition = None

        if len(children) > 0:
            loop_body = extract_statements(
                children[0],
                source_bytes
            )

        if len(children) > 1:
            condition = children[1]

        if condition:
            uses.update(
                get_references(condition)
            )

            function_calls.update(
                get_function_calls(condition)
            )

        condition_calls = (
            get_call_details(condition, source_bytes)
            if condition else []
        )

        return IRStatement(
            line=line,
            type="do_while",
            code=code,
            uses=sorted(uses - function_calls),
            function_calls=sorted(function_calls),
            call_details=condition_calls,
            expression=(
                get_source_code(condition, source_bytes)
                if condition else None
            ),
            loop_body=loop_body
        )

    elif kind == CursorKind.FOR_STMT:
        init_statement = None
        condition = None
        increment_statement = None
        loop_body = []

        if len(children) > 0:
            init_statement = parse_statement(
                children[0],
                source_bytes
            )

        if len(children) > 1:
            condition = children[1]

        if len(children) > 2:
            increment_statement = parse_statement(
                children[2],
                source_bytes
            )

        if len(children) > 3:
            loop_body = extract_statements(
                children[3],
                source_bytes
            )

        if condition:
            uses.update(
                get_references(condition)
            )

            function_calls.update(
                get_function_calls(condition)
            )

        condition_calls = (
            get_call_details(condition, source_bytes)
            if condition else []
        )

        return IRStatement(
            line=line,
            type="for",
            code=code,
            uses=sorted(uses - function_calls),
            function_calls=sorted(function_calls),
            call_details=condition_calls,
            expression=(
                get_source_code(condition, source_bytes)
                if condition else None
            ),
            init_statement=init_statement,
            increment_statement=increment_statement,
            loop_body=loop_body
        )

    elif kind == CursorKind.SWITCH_STMT:
        return parse_switch(cursor, source_bytes)

    elif kind == CursorKind.BREAK_STMT:
        statement_type = "break"

    elif kind == CursorKind.CONTINUE_STMT:
        statement_type = "continue"

    elif kind == CursorKind.RETURN_STMT:
        statement_type = "return"
        uses.update(
            get_references(cursor)
        )

    elif kind == CursorKind.CALL_EXPR:
        statement_type = (
            "function_call"
            if function_calls
            else "expression"
        )

        uses.update(
            get_references(cursor)
        )

    else:
        uses.update(
            get_references(cursor)
        )

    uses.difference_update(function_calls)

    return IRStatement(
        line=line,
        type=statement_type,
        code=code,
        definitions=sorted(definitions),
        uses=sorted(uses),
        function_calls=sorted(function_calls),
        call_details=call_details,
        uninitialized_definitions=sorted(
            uninitialized_definitions
        ),
        expression=code,
        operation_kind=operation_kind,
        is_builtin_operation=is_builtin_operation,
        volatile_access=volatile_access
    )


def extract_statements(cursor, source_bytes):
    statements = []

    for child in cursor.get_children():

        if child.kind == CursorKind.COMPOUND_STMT:
            statements.extend(
                extract_statements(
                    child,
                    source_bytes
                )
            )

        elif child.kind in (
            CursorKind.DECL_STMT,
            CursorKind.BINARY_OPERATOR,
            CursorKind.CALL_EXPR,
            CursorKind.RETURN_STMT,
            CursorKind.BREAK_STMT,
            CursorKind.CONTINUE_STMT,
            CursorKind.IF_STMT,
            CursorKind.WHILE_STMT,
            CursorKind.FOR_STMT,
            CursorKind.DO_STMT,
            CursorKind.SWITCH_STMT,
            CursorKind.UNARY_OPERATOR
        ):
            statements.append(
                parse_statement(
                    child,
                    source_bytes
                )
            )

        elif child.kind.is_expression():
            statements.append(
                parse_statement(
                    child,
                    source_bytes
                )
            )

    return statements


def parse_cpp(file_path):
    with open(file_path, "rb") as file:
        source_bytes = file.read()

    sdk_path = get_sdk_path()
    resource_path = get_clang_resource_path()

    include_path = os.path.join(
        sdk_path,
        "usr/include/c++/v1"
    )

    clang_include_path = os.path.join(
        resource_path,
        "include"
    )

    index = clang.cindex.Index.create()

    translation_unit = index.parse(
        file_path,
        args=[
            "-std=c++17",
            "-stdlib=libc++",
            "-isysroot", sdk_path,
            "-resource-dir", resource_path,
            "-isystem", include_path,
            "-isystem", clang_include_path
        ]
    )

    for diagnostic in translation_unit.diagnostics:
        print("Clang warning/error:", diagnostic)

    functions = []
    absolute_file_path = os.path.realpath(file_path)

    for cursor in translation_unit.cursor.get_children():

        if cursor.kind == CursorKind.FUNCTION_DECL:

            if not cursor.location.file:
                continue

            function_file = os.path.realpath(
                cursor.location.file.name
            )

            if function_file != absolute_file_path:
                continue

            statements = extract_statements(
                cursor,
                source_bytes
            )

            parameters = [
                IRParameter(
                    name=argument.spelling,
                    type=argument.type.spelling
                )
                for argument in cursor.get_arguments()
            ]

            functions.append(
                IRFunction(
                    name=cursor.spelling,
                    statements=statements,
                    return_type=cursor.result_type.spelling,
                    parameters=parameters
                )
            )

    return IRProgram(
        language="C++",
        functions=functions
    )
