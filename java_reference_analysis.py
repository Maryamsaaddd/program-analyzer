from dataclasses import dataclass, field
from typing import Dict, Set
import re


NULL = "NULL"
UNKNOWN = "UNKNOWN"
UNINITIALIZED = "UNINITIALIZED"


PRIMITIVE_TYPES = {
    "byte",
    "short",
    "int",
    "long",
    "float",
    "double",
    "boolean",
    "char"
}


def is_reference_type(type_name):
    """
    Return True if a Java type represents an object reference.

    Primitive arrays are references in Java, so int[] is
    classified as a reference type.
    """

    if not type_name:
        return False

    normalized = type_name.strip()

    if normalized.endswith("[]"):
        return True

    base_type = normalized.split("<", 1)[0].strip()

    return base_type not in PRIMITIVE_TYPES and base_type != "void"


@dataclass
class JavaReferenceResult:
    function_name: str

    reference_variables: Set[str] = field(default_factory=set)

    in_sets: Dict[int, Dict[str, Set[str]]] = field(
        default_factory=dict
    )

    out_sets: Dict[int, Dict[str, Set[str]]] = field(
        default_factory=dict
    )

    points_to: Dict[str, Set[str]] = field(default_factory=dict)

    aliases: Dict[str, Set[str]] = field(default_factory=dict)

    iterations: int = 0

    def to_dict(self):

        def convert(mapping):
            return {
                str(node_id): {
                    variable: sorted(targets)
                    for variable, targets in state.items()
                }
                for node_id, state in mapping.items()
            }

        return {
            "function_name": self.function_name,
            "analysis": "Java Flow-Sensitive Reference Analysis",
            "reference_variables": sorted(self.reference_variables),
            "IN": convert(self.in_sets),
            "OUT": convert(self.out_sets),
            "points_to": {
                variable: sorted(targets)
                for variable, targets in self.points_to.items()
            },
            "aliases": {
                variable: sorted(alias_set)
                for variable, alias_set in self.aliases.items()
            },
            "iterations": self.iterations
        }


class JavaReferenceAnalyzer:

    def __init__(self, cfg, parameters=None):

        self.cfg = cfg
        self.parameters = parameters or []

        self.reference_variables = set()

        self.in_sets = {}
        self.out_sets = {}

        self.predecessors = {
            node.id: set()
            for node in cfg.nodes
        }

        self.successors = {
            node.id: []
            for node in cfg.nodes
        }

        for edge in cfg.edges:
            self.predecessors[edge.target].add(edge.source)
            self.successors[edge.source].append(
                (edge.target, edge.label)
            )

        self.entry_node = next(
            (
                node for node in cfg.nodes
                if node.type.lower() == "entry"
            ),
            None
        )

        self.exit_node = next(
            (
                node for node in cfg.nodes
                if node.type.lower() == "exit"
            ),
            None
        )

        if self.entry_node is None:
            raise ValueError("CFG does not contain an entry node")

        if self.exit_node is None:
            raise ValueError("CFG does not contain an exit node")

        self.iterations = 0

    def identify_reference_variables(self):

        for parameter in self.parameters:
            if is_reference_type(parameter.type):
                self.reference_variables.add(parameter.name)

        for node in self.cfg.nodes:

            statement = node.statement

            if statement is None:
                continue

            for variable, type_name in statement.variable_types.items():

                if is_reference_type(type_name):
                    self.reference_variables.add(variable)

        return self.reference_variables

    def empty_state(self):
        return {
            variable: set()
            for variable in self.reference_variables
        }

    @staticmethod
    def copy_state(state):
        return {
            variable: set(targets)
            for variable, targets in state.items()
        }

    def join_states(self, states):

        result = self.empty_state()

        for state in states:
            for variable in self.reference_variables:
                result[variable].update(
                    state.get(variable, set())
                )

        return result

    @staticmethod
    def extract_initializer(code, variable):
        """
        Extract a simple initializer for a declared variable.

        Examples:
            Student first = new Student();
            Student second = first;
            Student student = null;
        """

        pattern = (
            r"\b"
            + re.escape(variable)
            + r"\s*=\s*(.*?)"
            + r"(?=,\s*[A-Za-z_$][\w$]*\s*=|;|$)"
        )

        match = re.search(pattern, code)

        if match:
            return match.group(1).strip()

        return None

    @staticmethod
    def extract_assignment(code):
        """
        Extract a simple Java variable assignment.

        This intentionally excludes comparisons and compound assignments.
        """

        code = code.strip().rstrip(";").strip()

        match = re.match(
            r"^([A-Za-z_$][\w$]*)\s*=\s*(?!=)(.*?)$",
            code
        )

        if not match:
            return None

        return match.group(1), match.group(2).strip()

    def evaluate_rhs(self, rhs, state, function_name, line, variable):

        rhs = rhs.strip().rstrip(";").strip()

        if rhs == "null":
            return {NULL}

        # Object creation.
        if re.match(r"^new\s+", rhs):
            return {
                f"ALLOC:{function_name}:{line}:{variable}"
            }

        # Reference copy.
        if re.fullmatch(r"[A-Za-z_$][\w$]*", rhs):

            if rhs in self.reference_variables:
                return set(state.get(rhs, set()))

            return {UNKNOWN}

        # Casts and more complex expressions are not resolved yet.
        if rhs:
            return {UNKNOWN}

        return {UNINITIALIZED}

    def transfer(self, node, incoming_state):

        state = self.copy_state(incoming_state)

        statement = node.statement

        if statement is None:
            return state

        code = statement.code.strip()

        if statement.type == "declaration":

            for variable in statement.definitions:

                if variable not in self.reference_variables:
                    continue

                rhs = self.extract_initializer(code, variable)

                if rhs is None:
                    state[variable] = {UNINITIALIZED}
                else:
                    state[variable] = self.evaluate_rhs(
                        rhs,
                        state,
                        self.cfg.function_name,
                        statement.line,
                        variable
                    )

            return state

        if statement.type == "assignment":

            assignment = self.extract_assignment(code)

            if assignment is None:
                return state

            lhs, rhs = assignment

            if lhs not in self.reference_variables:
                return state

            state[lhs] = self.evaluate_rhs(
                rhs,
                state,
                self.cfg.function_name,
                statement.line,
                lhs
            )

            return state

        return state

    def initialize_states(self):

        for node in self.cfg.nodes:
            self.in_sets[node.id] = self.empty_state()
            self.out_sets[node.id] = self.empty_state()

        # Method parameters may refer to objects supplied by callers.
        initial_state = self.empty_state()

        for parameter in self.parameters:

            if parameter.name not in self.reference_variables:
                continue

            initial_state[parameter.name] = {
                f"PARAM:{self.cfg.function_name}:{parameter.name}",
                NULL
            }

        self.out_sets[self.entry_node.id] = initial_state

    def run_fixed_point(self):

        self.initialize_states()

        changed = True

        while changed:

            changed = False
            self.iterations += 1

            if self.iterations > 10000:
                raise RuntimeError(
                    "Java reference analysis did not converge"
                )

            for node in self.cfg.nodes:

                node_id = node.id

                if node_id == self.entry_node.id:
                    continue

                incoming_states = [
                    self.out_sets[predecessor]
                    for predecessor in self.predecessors[node_id]
                ]

                new_in = self.join_states(incoming_states)

                new_out = self.transfer(node, new_in)

                if new_in != self.in_sets[node_id]:
                    self.in_sets[node_id] = new_in
                    changed = True

                if new_out != self.out_sets[node_id]:
                    self.out_sets[node_id] = new_out
                    changed = True

        return self

    def calculate_aliases(self, points_to):

        aliases = {
            variable: set()
            for variable in self.reference_variables
        }

        variables = sorted(self.reference_variables)

        for index, first in enumerate(variables):

            first_targets = {
                target
                for target in points_to.get(first, set())
                if target not in {
                    NULL,
                    UNKNOWN,
                    UNINITIALIZED
                }
            }

            for second in variables[index + 1:]:

                second_targets = {
                    target
                    for target in points_to.get(second, set())
                    if target not in {
                        NULL,
                        UNKNOWN,
                        UNINITIALIZED
                    }
                }

                if first_targets.intersection(second_targets):
                    aliases[first].add(second)
                    aliases[second].add(first)

        return aliases

    def analyze(self):

        self.identify_reference_variables()
        self.run_fixed_point()

        exit_state = self.in_sets[self.exit_node.id]

        points_to = self.copy_state(exit_state)

        aliases = self.calculate_aliases(points_to)

        return JavaReferenceResult(
            function_name=self.cfg.function_name,
            reference_variables=set(self.reference_variables),
            in_sets=self.in_sets,
            out_sets=self.out_sets,
            points_to=points_to,
            aliases=aliases,
            iterations=self.iterations
        )


def analyze_java_references(cfg, parameters=None):
    """
    Analyze Java reference assignments and points-to relationships.

    Initial supported features:
    - Reference-variable identification using IR type information.
    - Object allocations using new.
    - Reference assignments and copies.
    - Explicit null assignments.
    - Uninitialized local references.
    - CFG-based forward fixed-point propagation.
    - Alias-set calculation.
    """

    analyzer = JavaReferenceAnalyzer(
        cfg,
        parameters=parameters
    )

    return analyzer.analyze()
