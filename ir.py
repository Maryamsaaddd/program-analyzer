from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class IRParameter:
    name: str
    type: str

    def to_dict(self):
        return {
            "name": self.name,
            "type": self.type
        }


@dataclass
class IRFunctionCall:
    function_name: str
    arguments: List[str] = field(default_factory=list)
    line: int = 0

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "arguments": self.arguments,
            "line": self.line
        }


@dataclass
class IRCase:
    value: str
    line: int
    body: List["IRStatement"] = field(default_factory=list)
    labels: List[str] = field(default_factory=list)
    is_default: bool = False

    def to_dict(self):
        return {
            "value": self.value,
            "line": self.line,
            "body": [
                statement.to_dict()
                for statement in self.body
            ],
            "labels": self.labels,
            "is_default": self.is_default
        }


@dataclass
class IRStatement:
    line: int
    type: str
    code: str

    definitions: List[str] = field(default_factory=list)
    uses: List[str] = field(default_factory=list)
    function_calls: List[str] = field(default_factory=list)
    call_details: List[IRFunctionCall] = field(default_factory=list)

    uninitialized_definitions: List[str] = field(
        default_factory=list
    )

    # Maps each declared variable to its source-language type.
    variable_types: Dict[str, str] = field(
        default_factory=dict
    )

    expression: Optional[str] = None

    operation_kind: Optional[str] = None
    is_builtin_operation: bool = False
    volatile_access: bool = False

    then_body: List["IRStatement"] = field(default_factory=list)
    else_body: List["IRStatement"] = field(default_factory=list)
    loop_body: List["IRStatement"] = field(default_factory=list)

    # Explicitly preserved nested lexical blocks.
    block_body: List["IRStatement"] = field(default_factory=list)

    init_statement: Optional["IRStatement"] = None
    increment_statement: Optional["IRStatement"] = None

    cases: List[IRCase] = field(default_factory=list)
    default_body: List["IRStatement"] = field(default_factory=list)

    def to_dict(self):
        return {
            "line": self.line,
            "type": self.type,
            "code": self.code,
            "definitions": self.definitions,
            "uses": self.uses,
            "function_calls": self.function_calls,
            "call_details": [
                call.to_dict()
                for call in self.call_details
            ],
            "uninitialized_definitions": (
                self.uninitialized_definitions
            ),
            "variable_types": self.variable_types,
            "expression": self.expression,
            "operation_kind": self.operation_kind,
            "is_builtin_operation": self.is_builtin_operation,
            "volatile_access": self.volatile_access,
            "then_body": [
                statement.to_dict()
                for statement in self.then_body
            ],
            "else_body": [
                statement.to_dict()
                for statement in self.else_body
            ],
            "loop_body": [
                statement.to_dict()
                for statement in self.loop_body
            ],
            "block_body": [
                statement.to_dict()
                for statement in self.block_body
            ],
            "init_statement": (
                self.init_statement.to_dict()
                if self.init_statement else None
            ),
            "increment_statement": (
                self.increment_statement.to_dict()
                if self.increment_statement else None
            ),
            "cases": [
                case.to_dict()
                for case in self.cases
            ],
            "default_body": [
                statement.to_dict()
                for statement in self.default_body
            ]
        }


@dataclass
class IRFunction:
    name: str
    statements: List[IRStatement] = field(default_factory=list)
    return_type: str = "void"
    parameters: List[IRParameter] = field(default_factory=list)

    def to_dict(self):
        return {
            "name": self.name,
            "return_type": self.return_type,
            "parameters": [
                parameter.to_dict()
                for parameter in self.parameters
            ],
            "statements": [
                statement.to_dict()
                for statement in self.statements
            ]
        }


@dataclass
class IRProgram:
    language: str
    functions: List[IRFunction] = field(default_factory=list)

    def to_dict(self):
        return {
            "language": self.language,
            "functions": [
                function.to_dict()
                for function in self.functions
            ]
        }
