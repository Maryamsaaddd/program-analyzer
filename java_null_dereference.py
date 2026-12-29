from dataclasses import dataclass, field
from typing import Dict, List, Set
import re


NULL = "NULL"
NON_NULL = "NON_NULL"


@dataclass
class JavaNullFinding:
    variable: str
    line: int
    code: str
    severity: str
    message: str

    def to_dict(self):
        return {
            "variable": self.variable,
            "line": self.line,
            "code": self.code,
            "severity": self.severity,
            "message": self.message
        }


@dataclass
class JavaNullAnalysisResult:
    function_name: str
    findings: List[JavaNullFinding] = field(default_factory=list)
    in_sets: Dict[int, Dict[str, Set[str]]] = field(default_factory=dict)
    out_sets: Dict[int, Dict[str, Set[str]]] = field(default_factory=dict)
    iterations: int = 0

    def to_dict(self):

        def convert(mapping):
            return {
                str(node_id): {
                    variable: sorted(states)
                    for variable, states in state.items()
                }
                for node_id, state in mapping.items()
            }

        return {
            "function_name": self.function_name,
            "analysis": "Java Null Dereference Analysis",
            "findings": [
                finding.to_dict()
                for finding in self.findings
            ],
            "IN": convert(self.in_sets),
            "OUT": convert(self.out_sets),
            "iterations": self.iterations
        }


class JavaNullDereferenceAnalyzer:

    def __init__(self, cfg, parameters=None):

        self.cfg = cfg
        self.parameters = parameters or []

        self.reference_variables = set()

        self.in_sets = {}
        self.out_sets = {}

        self.findings = {}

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

        if self.entry_node is None:
            raise ValueError("CFG does not contain an entry node")

        self.exit_node = next(
            (
                node for node in cfg.nodes
                if node.type.lower() == "exit"
            ),
            None
        )

        if self.exit_node is None:
            raise ValueError("CFG does not contain an exit node")

        self.iterations = 0

    def identify_reference_variables(self):

        for parameter in self.parameters:

            type_name = parameter.type.strip()

            if type_name not in {
                "byte", "short", "int", "long",
                "float", "double", "boolean", "char", "void"
            }:
                self.reference_variables.add(parameter.name)

        for node in self.cfg.nodes:

            statement = node.statement

            if statement is None:
                continue

            for variable, type_name in statement.variable_types.items():

                type_name = type_name.strip()

                if (
                    type_name.endswith("[]")
                    or type_name not in {
                        "byte", "short", "int", "long",
                        "float", "double", "boolean", "char", "void"
                    }
                ):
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
            variable: set(values)
            for variable, values in state.items()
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
    def extract_assignment(code):

        code = code.strip().rstrip(";").strip()

        match = re.match(
            r"^([A-Za-z_$][\w$]*)\s*=\s*(?!=)(.*?)$",
            code
        )

        if match:
            return match.group(1), match.group(2).strip()

        return None

    def evaluate_rhs(self, rhs, state):

        rhs = rhs.strip().rstrip(";").strip()

        if rhs == "null":
            return {NULL}

        if re.match(r"^new\s+", rhs):
            return {NON_NULL}

        if re.fullmatch(r"[A-Za-z_$][\w$]*", rhs):

            if rhs in self.reference_variables:
                return set(state.get(rhs, {NULL, NON_NULL}))

            return {NULL, NON_NULL}

        # Unknown method returns, casts, and complex expressions.
        return {NULL, NON_NULL}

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

                pattern = (
                    r"\b"
                    + re.escape(variable)
                    + r"\s*=\s*(.*?)"
                    + r"(?=,\s*[A-Za-z_$][\w$]*\s*=|;|$)"
                )

                match = re.search(pattern, code)

                if match:
                    rhs = match.group(1).strip()
                    state[variable] = self.evaluate_rhs(rhs, state)
                else:
                    state[variable] = {NULL, NON_NULL}

            return state

        if statement.type == "assignment":

            assignment = self.extract_assignment(code)

            if assignment is None:
                return state

            lhs, rhs = assignment

            if lhs in self.reference_variables:
                state[lhs] = self.evaluate_rhs(rhs, state)

            return state

        return state

    def refine_edge(self, source_node, edge_label, state):

        refined = self.copy_state(state)

        statement = source_node.statement

        if statement is None or statement.type != "if":
            return refined

        condition = statement.code

        match = re.search(
            r"\b([A-Za-z_$][\w$]*)\s*(==|!=)\s*null\b"
            r"|\bnull\s*(==|!=)\s*([A-Za-z_$][\w$]*)\b",
            condition
        )

        if not match:
            return refined

        if match.group(1):
            variable = match.group(1)
            operator = match.group(2)
        else:
            variable = match.group(4)
            operator = match.group(3)

        if variable not in self.reference_variables:
            return refined

        is_true = edge_label.upper() == "TRUE"
        is_not_null = (
            (operator == "!=" and is_true)
            or (operator == "==" and not is_true)
        )

        refined[variable] = (
            {NON_NULL} if is_not_null else {NULL}
        )

        return refined

    @staticmethod
    def find_dereferenced_variables(statement):

        code = statement.code

        patterns = [
            r"\b([A-Za-z_$][\w$]*)\s*\.\s*[A-Za-z_$][\w$]*\s*\(",
            r"\b([A-Za-z_$][\w$]*)\s*\.\s*[A-Za-z_$][\w$]*\b",
            r"\b([A-Za-z_$][\w$]*)\s*\["
        ]

        found = set()

        for pattern in patterns:
            for match in re.finditer(pattern, code):
                found.add(match.group(1))

        return found

    def inspect_dereferences(self, node, state):

        statement = node.statement

        if statement is None:
            return

        dereferenced = self.find_dereferenced_variables(statement)

        for variable in dereferenced:

            if variable not in self.reference_variables:
                continue

            possible_states = state.get(
                variable,
                {NULL, NON_NULL}
            )

            if possible_states == {NULL}:
                severity = "DEFINITE"
                message = (
                    f"Reference '{variable}' is definitely null "
                    "when dereferenced."
                )

            elif NULL in possible_states:
                severity = "POSSIBLE"
                message = (
                    f"Reference '{variable}' may be null "
                    "when dereferenced."
                )

            else:
                continue

            key = (
                statement.line,
                variable,
                severity
            )

            self.findings[key] = JavaNullFinding(
                variable=variable,
                line=statement.line,
                code=statement.code,
                severity=severity,
                message=message
            )

    def initialize_states(self):

        for node in self.cfg.nodes:
            self.in_sets[node.id] = self.empty_state()
            self.out_sets[node.id] = self.empty_state()

        initial_state = self.empty_state()

        for parameter in self.parameters:

            if parameter.name in self.reference_variables:
                initial_state[parameter.name] = {
                    NULL,
                    NON_NULL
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
                    "Java null analysis did not converge"
                )

            for node in self.cfg.nodes:

                node_id = node.id

                if node_id == self.entry_node.id:
                    continue

                incoming_states = []

                for predecessor in self.predecessors[node_id]:

                    predecessor_node = next(
                        item for item in self.cfg.nodes
                        if item.id == predecessor
                    )

                    for target, label in self.successors[predecessor]:

                        if target != node_id:
                            continue

                        edge_state = self.refine_edge(
                            predecessor_node,
                            label,
                            self.out_sets[predecessor]
                        )

                        incoming_states.append(edge_state)

                new_in = self.join_states(incoming_states)
                new_out = self.transfer(node, new_in)

                if new_in != self.in_sets[node_id]:
                    self.in_sets[node_id] = new_in
                    changed = True

                if new_out != self.out_sets[node_id]:
                    self.out_sets[node_id] = new_out
                    changed = True

        return self

    def analyze(self):

        self.identify_reference_variables()
        self.run_fixed_point()

        # Inspect each node using its final IN state.
        for node in self.cfg.nodes:
            self.inspect_dereferences(
                node,
                self.in_sets[node.id]
            )

        return JavaNullAnalysisResult(
            function_name=self.cfg.function_name,
            findings=list(self.findings.values()),
            in_sets=self.in_sets,
            out_sets=self.out_sets,
            iterations=self.iterations
        )


def analyze_java_null_dereferences(cfg, parameters=None):
    analyzer = JavaNullDereferenceAnalyzer(
        cfg,
        parameters=parameters
    )

    return analyzer.analyze()
