from dataclasses import dataclass, field
from typing import List

from analyses.reaching_definitions import analyze_reaching_definitions


@dataclass
class OverwrittenDefinition:
    function_name: str
    variable: str
    line: int
    statement: str
    overwritten_by: List[dict] = field(default_factory=list)

    reason: str = (
        "This definition is overwritten before its value is used."
    )

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "variable": self.variable,
            "line": self.line,
            "statement": self.statement,
            "overwritten_by": self.overwritten_by,
            "reason": self.reason
        }


@dataclass
class RedundantDefinitionsResult:
    function_name: str
    findings: List[OverwrittenDefinition] = field(
        default_factory=list
    )

    @property
    def overwritten_count(self):
        return len(self.findings)

    def to_dict(self):
        return {
            "function_name": self.function_name,
            "overwritten_count": self.overwritten_count,
            "findings": [
                finding.to_dict()
                for finding in self.findings
            ]
        }


def analyze_redundant_definitions(cfg):
    """
    Detect initialized definitions that are overwritten before use.

    Declarations without initializers are excluded because they
    introduce variables but do not assign values.
    """

    reaching = analyze_reaching_definitions(cfg)

    result = RedundantDefinitionsResult(
        function_name=cfg.function_name
    )

    # Collect definitions that represent actual value assignments.
    # Keep Reaching Definitions unchanged for other analyses.
    uninitialized_definition_ids = set()

    for node in cfg.nodes:
        statement = node.statement

        if statement is None:
            continue

        for variable in statement.uninitialized_definitions:
            uninitialized_definition_ids.add(
                f"D{node.id}_{variable}"
            )

    # -------------------------------------------------
    # STEP 1: Find initialized definitions reaching uses
    # -------------------------------------------------

    definitions_reaching_uses = set()

    for node in cfg.nodes:

        if node.statement is None:
            continue

        for variable in node.statement.uses:

            for definition_id in reaching.in_sets[node.id]:

                if definition_id in uninitialized_definition_ids:
                    continue

                definition = reaching.definitions.get(
                    definition_id
                )

                if (
                    definition
                    and definition["variable"] == variable
                ):
                    definitions_reaching_uses.add(
                        definition_id
                    )

    # -------------------------------------------------
    # STEP 2: Find initialized definitions overwritten
    # -------------------------------------------------

    definitions_killed_by = {}

    for node in cfg.nodes:

        node_id = node.id

        if node.statement is None:
            continue

        generated = reaching.gen[node_id]

        if not generated:
            continue

        reaching_definitions = reaching.in_sets[node_id]

        for generated_id in generated:

            if generated_id in uninitialized_definition_ids:
                continue

            new_definition = reaching.definitions.get(
                generated_id
            )

            if new_definition is None:
                continue

            variable = new_definition["variable"]

            for old_id in reaching.kill[node_id]:

                if old_id in uninitialized_definition_ids:
                    continue

                if old_id not in reaching_definitions:
                    continue

                old_definition = reaching.definitions.get(old_id)

                if (
                    old_definition
                    and old_definition["variable"] == variable
                ):
                    definitions_killed_by.setdefault(
                        old_id, []
                    ).append(new_definition)

    # -------------------------------------------------
    # STEP 3: Report overwritten definitions not used
    # -------------------------------------------------

    for definition_id, replacements in definitions_killed_by.items():

        if definition_id in definitions_reaching_uses:
            continue

        original = reaching.definitions[definition_id]

        unique_replacements = {
            replacement["id"]: replacement
            for replacement in replacements
        }

        result.findings.append(
            OverwrittenDefinition(
                function_name=cfg.function_name,
                variable=original["variable"],
                line=original["line"],
                statement=original["statement"],
                overwritten_by=[
                    {
                        "line": replacement["line"],
                        "statement": replacement["statement"]
                    }
                    for replacement in unique_replacements.values()
                ]
            )
        )

    result.findings.sort(
        key=lambda finding: (
            finding.line,
            finding.variable
        )
    )

    return result
