from dataclasses import dataclass, field
from typing import Dict, Set, List
import re


@dataclass
class AndersenResult:
    points_to: Dict[str, Set[str]] = field(default_factory=dict)
    aliases: Dict[str, Set[str]] = field(default_factory=dict)

    address_constraints: List[dict] = field(default_factory=list)
    copy_constraints: List[dict] = field(default_factory=list)
    load_constraints: List[dict] = field(default_factory=list)
    store_constraints: List[dict] = field(default_factory=list)

    iterations: int = 0

    def to_dict(self):
        return {
            "algorithm": "Andersen Inclusion-Based Pointer Analysis",
            "flow_sensitive": False,
            "context_sensitive": False,
            "points_to": {
                variable: sorted(objects)
                for variable, objects in self.points_to.items()
            },
            "aliases": {
                variable: sorted(alias_set)
                for variable, alias_set in self.aliases.items()
            },
            "constraints": {
                "address": self.address_constraints,
                "copy": self.copy_constraints,
                "load": self.load_constraints,
                "store": self.store_constraints
            },
            "constraint_counts": {
                "address": len(self.address_constraints),
                "copy": len(self.copy_constraints),
                "load": len(self.load_constraints),
                "store": len(self.store_constraints)
            },
            "iterations": self.iterations
        }


class AndersenAnalyzer:

    def __init__(self, program):
        self.program = program

        self.functions = {
            function.name: function
            for function in program.functions
        }

        self.pointer_variables = set()

        self.address_constraints = []
        self.copy_constraints = []
        self.load_constraints = []
        self.store_constraints = []

        self.points_to = {}
        self.iterations = 0

    @staticmethod
    def qualified(function_name, variable):
        return f"{function_name}::{variable}"

    def collect_statements(self, statements):
        """
        Recursively collect statements from nested control structures.
        """

        for statement in statements:
            yield statement

            yield from self.collect_statements(
                statement.then_body
            )

            yield from self.collect_statements(
                statement.else_body
            )

            yield from self.collect_statements(
                statement.loop_body
            )

            if statement.init_statement:
                yield from self.collect_statements(
                    [statement.init_statement]
                )

            if statement.increment_statement:
                yield from self.collect_statements(
                    [statement.increment_statement]
                )

            for case in statement.cases:
                yield from self.collect_statements(case.body)

            yield from self.collect_statements(
                statement.default_body
            )

    def identify_pointer_variables(self):
        """
        Identify pointer parameters and locally declared pointers.
        """

        for function in self.program.functions:

            for parameter in function.parameters:

                if "*" in parameter.type:
                    self.pointer_variables.add(
                        self.qualified(
                            function.name,
                            parameter.name
                        )
                    )

            for statement in self.collect_statements(
                function.statements
            ):

                if statement.type != "declaration":
                    continue

                for match in re.finditer(
                    r'\*\s*([A-Za-z_]\w*)',
                    statement.code
                ):

                    variable = match.group(1)

                    if variable in statement.definitions:
                        self.pointer_variables.add(
                            self.qualified(
                                function.name,
                                variable
                            )
                        )

        self.points_to = {
            variable: set()
            for variable in self.pointer_variables
        }

    def add_address(self, destination, target):
        if destination not in self.pointer_variables:
            return

        self.address_constraints.append({
            "destination": destination,
            "target": target
        })

    def add_copy(self, destination, source):
        if (
            destination not in self.pointer_variables
            or source not in self.pointer_variables
        ):
            return

        self.copy_constraints.append({
            "destination": destination,
            "source": source
        })

    def add_load(self, destination, source_pointer):
        if (
            destination not in self.pointer_variables
            or source_pointer not in self.pointer_variables
        ):
            return

        self.load_constraints.append({
            "destination": destination,
            "source_pointer": source_pointer
        })

    def add_store(self, destination_pointer, source):
        if destination_pointer not in self.pointer_variables:
            return

        if isinstance(source, str):
            self.store_constraints.append({
                "destination_pointer": destination_pointer,
                "source": source
            })

    def parse_rhs(self, function_name, destination, rhs):
        """
        Extract address, copy, and load constraints from an RHS.
        """

        rhs = rhs.strip().rstrip(";")

        address_match = re.fullmatch(
            r"&\s*([A-Za-z_]\w*)",
            rhs
        )

        if address_match:
            target = self.qualified(
                function_name,
                address_match.group(1)
            )

            self.add_address(destination, target)
            return

        load_match = re.fullmatch(
            r"\*\s*([A-Za-z_]\w*)",
            rhs
        )

        if load_match:
            source_pointer = self.qualified(
                function_name,
                load_match.group(1)
            )

            self.add_load(destination, source_pointer)
            return

        copy_match = re.fullmatch(
            r"[A-Za-z_]\w*",
            rhs
        )

        if copy_match:
            source = self.qualified(
                function_name,
                rhs
            )

            self.add_copy(destination, source)

    def process_declaration(self, function_name, statement):
        """
        Process pointer declarations, including multiple declarations.

        Example:
            int *p = &x, *q = &y;
        """

        code = statement.code.strip().rstrip(";")

        declarators = code.split(",")

        for declarator in declarators:

            pointer_match = re.search(
                r"\*\s*([A-Za-z_]\w*)",
                declarator
            )

            if not pointer_match:
                continue

            variable = pointer_match.group(1)

            destination = self.qualified(
                function_name,
                variable
            )

            if destination not in self.pointer_variables:
                continue

            assignment_match = re.search(
                rf"\b{re.escape(variable)}\s*=\s*(.+)$",
                declarator
            )

            if not assignment_match:
                continue

            rhs = assignment_match.group(1).strip()

            self.parse_rhs(
                function_name,
                destination,
                rhs
            )

    def process_assignment(self, function_name, statement):
        """
        Process ordinary pointer assignments and pointer stores.
        """

        code = statement.code.strip().rstrip(";")

        # Store: *p = q or *p = &x
        store_match = re.fullmatch(
            r"\*\s*([A-Za-z_]\w*)\s*=\s*(.+)",
            code
        )

        if store_match:

            destination_pointer = self.qualified(
                function_name,
                store_match.group(1)
            )

            rhs = store_match.group(2).strip()

            address_match = re.fullmatch(
                r"&\s*([A-Za-z_]\w*)",
                rhs
            )

            if address_match:
                target = self.qualified(
                    function_name,
                    address_match.group(1)
                )

                self.add_store(
                    destination_pointer,
                    f"&{target}"
                )
                return

            if re.fullmatch(r"[A-Za-z_]\w*", rhs):
                source = self.qualified(
                    function_name,
                    rhs
                )

                self.add_store(
                    destination_pointer,
                    source
                )

            return

        # Ordinary assignment: p = ...
        assignment_match = re.fullmatch(
            r"([A-Za-z_]\w*)\s*=\s*(.+)",
            code
        )

        if not assignment_match:
            return

        variable = assignment_match.group(1)

        destination = self.qualified(
            function_name,
            variable
        )

        if destination not in self.pointer_variables:
            return

        rhs = assignment_match.group(2).strip()

        # Null assignments do not create points-to constraints.
        # Andersen is flow-insensitive, so they do not kill old targets.
        if rhs in ("nullptr", "NULL", "0"):
            return

        self.parse_rhs(
            function_name,
            destination,
            rhs
        )

    def collect_call_constraints(self):
        """
        Connect pointer actual arguments to pointer formal parameters.
        """

        for caller in self.program.functions:

            for statement in self.collect_statements(
                caller.statements
            ):

                for call in statement.call_details:

                    callee = self.functions.get(
                        call.function_name
                    )

                    if callee is None:
                        continue

                    for parameter, argument in zip(
                        callee.parameters,
                        call.arguments
                    ):

                        if "*" not in parameter.type:
                            continue

                        destination = self.qualified(
                            callee.name,
                            parameter.name
                        )

                        argument = argument.strip()

                        address_match = re.fullmatch(
                            r"&\s*([A-Za-z_]\w*)",
                            argument
                        )

                        if address_match:
                            target = self.qualified(
                                caller.name,
                                address_match.group(1)
                            )

                            self.add_address(
                                destination,
                                target
                            )

                        elif re.fullmatch(
                            r"[A-Za-z_]\w*",
                            argument
                        ):

                            source = self.qualified(
                                caller.name,
                                argument
                            )

                            self.add_copy(
                                destination,
                                source
                            )

    def collect_constraints(self):
        """
        Extract constraints from all functions.
        """

        self.identify_pointer_variables()

        for function in self.program.functions:

            for statement in self.collect_statements(
                function.statements
            ):

                if statement.type == "declaration":
                    self.process_declaration(
                        function.name,
                        statement
                    )

                elif statement.type == "assignment":
                    self.process_assignment(
                        function.name,
                        statement
                    )

        self.collect_call_constraints()
        self.collect_return_constraints()

    def collect_return_constraints(self):
        """
        Propagate pointer return values to the receiving pointer variable.

        Supports:
            int* getPointer(int* p) { return p; }
            int* getAddress() { return &x; }
        """

        for caller in self.program.functions:
            for statement in self.collect_statements(caller.statements):

                if statement.type not in ("declaration", "assignment"):
                    continue

                code = statement.code.strip().rstrip(";")

                destination_match = re.search(
                    r"([A-Za-z_]\w*)\s*=\s*",
                    code
                )

                if not destination_match:
                    continue

                destination = self.qualified(
                    caller.name,
                    destination_match.group(1)
                )

                if destination not in self.pointer_variables:
                    continue

                for call in statement.call_details:
                    callee = self.functions.get(call.function_name)

                    if callee is None or "*" not in callee.return_type:
                        continue

                    for return_statement in self.collect_statements(
                        callee.statements
                    ):
                        if return_statement.type != "return":
                            continue

                        return_match = re.fullmatch(
                            r"return\s+(.+?)\s*;?",
                            return_statement.code.strip()
                        )

                        if not return_match:
                            continue

                        expression = return_match.group(1).strip()

                        address_match = re.fullmatch(
                            r"&\s*([A-Za-z_]\w*)",
                            expression
                        )

                        if address_match:
                            target = self.qualified(
                                callee.name,
                                address_match.group(1)
                            )
                            self.add_address(destination, target)
                            continue

                        variable_match = re.fullmatch(
                            r"[A-Za-z_]\w*",
                            expression
                        )

                        if variable_match:
                            source = self.qualified(
                                callee.name,
                                expression
                            )
                            self.add_copy(destination, source)

    def solve(self):
        """
        Solve Andersen inclusion constraints to a fixed point.
        """

        changed = True

        while changed:

            changed = False
            self.iterations += 1

            # Address constraints:
            # target belongs to PointsTo(destination).
            for constraint in self.address_constraints:

                destination = constraint["destination"]
                target = constraint["target"]

                before = len(self.points_to[destination])

                self.points_to[destination].add(target)

                if len(self.points_to[destination]) != before:
                    changed = True

            # Copy constraints:
            # PointsTo(source) is included in PointsTo(destination).
            for constraint in self.copy_constraints:

                destination = constraint["destination"]
                source = constraint["source"]

                before = len(self.points_to[destination])

                self.points_to[destination].update(
                    self.points_to[source]
                )

                if len(self.points_to[destination]) != before:
                    changed = True

            # Load constraints:
            # For every object o in PointsTo(source_pointer),
            # PointsTo(o) is included in PointsTo(destination).
            for constraint in self.load_constraints:

                destination = constraint["destination"]
                source_pointer = constraint["source_pointer"]

                for target in list(
                    self.points_to[source_pointer]
                ):

                    if target not in self.points_to:
                        continue

                    before = len(self.points_to[destination])

                    self.points_to[destination].update(
                        self.points_to[target]
                    )

                    if len(self.points_to[destination]) != before:
                        changed = True

            # Store constraints:
            # For every object o in PointsTo(destination_pointer),
            # source points-to information is included in PointsTo(o).
            for constraint in self.store_constraints:

                destination_pointer = constraint[
                    "destination_pointer"
                ]

                source = constraint["source"]

                for target in list(
                    self.points_to[destination_pointer]
                ):

                    if target not in self.points_to:
                        continue

                    before = len(self.points_to[target])

                    if source.startswith("&"):
                        self.points_to[target].add(
                            source[1:]
                        )

                    elif source in self.points_to:
                        self.points_to[target].update(
                            self.points_to[source]
                        )

                    if len(self.points_to[target]) != before:
                        changed = True

    def build_aliases(self):
        """
        Two pointer variables may alias if their points-to sets overlap.
        """

        aliases = {
            variable: set()
            for variable in self.pointer_variables
        }

        pointers = sorted(self.pointer_variables)

        for index, first in enumerate(pointers):

            for second in pointers[index + 1:]:

                if self.points_to[first] & self.points_to[second]:
                    aliases[first].add(second)
                    aliases[second].add(first)

        return aliases

    def analyze(self):
        self.collect_constraints()
        self.solve()

        return AndersenResult(
            points_to=self.points_to,
            aliases=self.build_aliases(),
            address_constraints=self.address_constraints,
            copy_constraints=self.copy_constraints,
            load_constraints=self.load_constraints,
            store_constraints=self.store_constraints,
            iterations=self.iterations
        )


def analyze_andersen(program):
    """
    Public entry point for Andersen's pointer analysis.
    """

    analyzer = AndersenAnalyzer(program)
    return analyzer.analyze()
