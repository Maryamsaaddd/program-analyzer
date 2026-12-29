from graphviz import Digraph
import os
import re

from cfg.cfg_builder import build_cfg


SUPPORTED_ANALYSES = {
    "reaching_definitions",
    "live_variables",
    "available_expressions",
    "very_busy_expressions",
    "pointer_analysis",
    "andersen_pointer_analysis",
    "null_dereference",
    "java_null_dereference",
    "uninitialized_variables",
    "dead_code",
    "redundant_definitions",
    "dangling_pointer"
}


ISSUE_STYLES = {
    "null_dereference": ("mistyrose", "red"),
    "java_null_dereference": ("mistyrose", "red"),
    "uninitialized_variables": ("moccasin", "darkorange"),
    "dead_code": ("lightyellow", "goldenrod"),
    "redundant_definitions": ("lemonchiffon", "darkorange"),
    "dangling_pointer": ("mistyrose", "red")
}


def sanitize_label(text, max_length=55):
    if text is None:
        return ""

    text = str(text).strip()
    text = re.sub(r"\s+", " ", text)

    if len(text) > max_length:
        text = text[:max_length - 3] + "..."

    return text


def get_node_color(node_type):
    node_type = node_type.lower()

    if node_type == "entry":
        return "lightgreen", "oval"

    if node_type == "exit":
        return "lightcoral", "oval"

    if node_type in ("if", "while", "for", "do_while", "switch"):
        return "lightyellow", "diamond"

    if node_type == "return":
        return "lightblue", "parallelogram"

    if node_type in ("break", "continue"):
        return "mistyrose", "box"

    return "lightgray", "box"


def format_analysis_data(analysis_result, node_id, analysis_type):

    if analysis_result is None:
        return ""

    if analysis_type not in SUPPORTED_ANALYSES:
        raise ValueError(f"Unsupported analysis: {analysis_type}")

    if analysis_type == "pointer_analysis":

        in_state = analysis_result.in_sets.get(node_id, {})
        out_state = analysis_result.out_sets.get(node_id, {})

        def format_pointers(state):
            if not state:
                return "  None"

            return "\n".join(
                f"  {pointer} -> {{{', '.join(sorted(targets))}}}"
                for pointer, targets in sorted(state.items())
            )

        return (
            "\n\nIN:\n"
            + format_pointers(in_state)
            + "\nOUT:\n"
            + format_pointers(out_state)
        )

    if analysis_type == "andersen_pointer_analysis":

        pointer_text = "\n".join(
            f"  {pointer} -> {{{', '.join(sorted(targets))}}}"
            for pointer, targets in sorted(analysis_result.points_to.items())
        ) or "  None"

        alias_text = "\n".join(
            f"  {pointer} may alias {{{', '.join(sorted(targets))}}}"
            for pointer, targets in sorted(analysis_result.aliases.items())
            if targets
        ) or "  None"

        return (
            "\n\nPROGRAM POINTS-TO SETS (FLOW-INSENSITIVE):\n"
            + pointer_text
            + "\nALIASES:\n"
            + alias_text
            + f"\nIterations: {analysis_result.iterations}"
        )

    if analysis_type == "reaching_definitions":

        return (
            f"\n\nGEN: {sorted(analysis_result.gen.get(node_id, set()))}"
            f"\nKILL: {sorted(analysis_result.kill.get(node_id, set()))}"
            f"\nIN: {sorted(analysis_result.in_sets.get(node_id, set()))}"
            f"\nOUT: {sorted(analysis_result.out_sets.get(node_id, set()))}"
        )

    if analysis_type == "live_variables":

        return (
            f"\n\nUSE: {sorted(analysis_result.use.get(node_id, set()))}"
            f"\nDEF: {sorted(analysis_result.definitions.get(node_id, set()))}"
            f"\nIN: {sorted(analysis_result.in_sets.get(node_id, set()))}"
            f"\nOUT: {sorted(analysis_result.out_sets.get(node_id, set()))}"
        )

    if analysis_type in (
        "available_expressions",
        "very_busy_expressions"
    ):

        return (
            f"\n\nGEN: {sorted(analysis_result.gen.get(node_id, set()))}"
            f"\nKILL: {sorted(analysis_result.kill.get(node_id, set()))}"
            f"\nIN: {sorted(analysis_result.in_sets.get(node_id, set()))}"
            f"\nOUT: {sorted(analysis_result.out_sets.get(node_id, set()))}"
        )

    return ""


def _finding_line(finding):
    return getattr(finding, "line", None)


def _finding_message(finding):
    return (
        getattr(finding, "message", None)
        or getattr(finding, "reason", None)
        or "Potential issue detected"
    )


def visualize_cfg(
    cfg,
    output_path="output/cfg",
    output_format="png",
    view=False,
    analysis_result=None,
    analysis_type=None,
    findings=None,
    summary=None
):
    """
    Generate a CFG visualization.

    Supports data-flow annotations, issue highlighting,
    and an optional analysis summary.
    """

    if analysis_result is not None and analysis_type is None:
        raise ValueError(
            "analysis_type is required when analysis_result is provided"
        )

    if analysis_type is not None:
        if analysis_type not in SUPPORTED_ANALYSES:
            raise ValueError(f"Unsupported analysis: {analysis_type}")

    findings = findings or []

    findings_by_line = {}

    for finding in findings:
        line = _finding_line(finding)

        if line is not None:
            findings_by_line.setdefault(line, []).append(finding)

    output_directory = os.path.dirname(output_path)

    if output_directory:
        os.makedirs(output_directory, exist_ok=True)

    graph = Digraph(
        name=cfg.function_name,
        format=output_format
    )

    graph.attr(
        rankdir="TB",
        labelloc="t",
        fontsize="18",
        nodesep="0.6",
        ranksep="0.7"
    )

    title = f"Control Flow Graph: {cfg.function_name}"

    if analysis_type:
        title += (
            f"\nAnalysis: "
            f"{analysis_type.replace('_', ' ').title()}"
        )

    if summary:
        title += f"\n{summary}"

    graph.attr(label=title)

    graph.attr(
        "node",
        style="rounded,filled",
        fontname="Helvetica",
        fontsize="9",
        margin="0.15"
    )

    graph.attr(
        "edge",
        fontname="Helvetica",
        fontsize="9"
    )

    for node in cfg.nodes:

        color, shape = get_node_color(node.type)
        border_color = "black"
        penwidth = "1"

        if node.statement is not None:
            code = sanitize_label(
                node.statement.code or node.statement.type
            )
            line = node.statement.line
        else:
            code = node.label or node.type.upper()
            line = None

        label = f"{node.id}: {code}"

        if line is not None:
            label += f"\nLine: {line}"

        if analysis_result is not None:
            label += format_analysis_data(
                analysis_result,
                node.id,
                analysis_type
            )

        node_findings = findings_by_line.get(line, [])

        if node_findings and analysis_type in ISSUE_STYLES:
            color, border_color = ISSUE_STYLES[analysis_type]
            penwidth = "3"

            messages = [
                sanitize_label(_finding_message(finding), 100)
                for finding in node_findings
            ]

            label += "\n\nISSUE:"
            label += "\n" + "\n".join(messages)

        graph.node(
            str(node.id),
            label=label,
            shape=shape,
            fillcolor=color,
            color=border_color,
            penwidth=penwidth
        )

    for edge in cfg.edges:
        graph.edge(
            str(edge.source),
            str(edge.target),
            label=edge.label or ""
        )

    generated_path = graph.render(
        filename=os.path.basename(output_path),
        directory=output_directory or ".",
        cleanup=True,
        view=view
    )

    return generated_path


def visualize_cfg_with_analysis(
    cfg,
    analysis_result,
    analysis_type,
    output_path=None,
    output_format="png",
    view=False
):
    """Generate a CFG annotated with one data-flow analysis."""

    if output_path is None:
        output_path = os.path.join(
            "output",
            f"{cfg.function_name}_{analysis_type}"
        )

    summary = None

    if analysis_type == "andersen_pointer_analysis":
        summary = "Andersen analysis is flow-insensitive"

    return visualize_cfg(
        cfg,
        output_path=output_path,
        output_format=output_format,
        view=view,
        analysis_result=analysis_result,
        analysis_type=analysis_type,
        summary=summary
    )


def visualize_cfg_with_findings(
    cfg,
    findings,
    analysis_type,
    output_path=None,
    output_format="png",
    view=False,
    summary=None
):
    """Generate a CFG with source-line-based issue highlighting."""

    if analysis_type not in ISSUE_STYLES:
        raise ValueError(
            f"Unsupported issue visualization: {analysis_type}"
        )

    if output_path is None:
        output_path = os.path.join(
            "output",
            "analysis",
            f"{cfg.function_name}_{analysis_type}"
        )

    return visualize_cfg(
        cfg,
        output_path=output_path,
        output_format=output_format,
        view=view,
        analysis_type=analysis_type,
        findings=findings,
        summary=summary
    )


def visualize_all_cfgs(program, output_directory="output/cfg"):
    """Generate a standard CFG for every function."""

    os.makedirs(output_directory, exist_ok=True)

    generated_files = {}

    for function in program.functions:
        cfg = build_cfg(function)

        output_path = os.path.join(
            output_directory,
            function.name
        )

        generated_files[function.name] = visualize_cfg(
            cfg,
            output_path=output_path
        )

    return generated_files


def visualize_all_cfgs_with_analysis(
    program,
    analysis_type,
    output_directory="output/analysis"
):
    """Generate an analysis-aware CFG for every function."""

    if analysis_type not in SUPPORTED_ANALYSES:
        raise ValueError(f"Unsupported analysis: {analysis_type}")

    os.makedirs(output_directory, exist_ok=True)

    generated_files = {}

    for function in program.functions:

        cfg = build_cfg(function)

        if analysis_type == "reaching_definitions":
            from analyses.reaching_definitions import analyze_reaching_definitions
            result = analyze_reaching_definitions(cfg)

        elif analysis_type == "live_variables":
            from analyses.live_variables import analyze_live_variables
            result = analyze_live_variables(cfg)

        elif analysis_type == "available_expressions":
            from analyses.available_expressions import analyze_available_expressions
            result = analyze_available_expressions(cfg)

        elif analysis_type == "very_busy_expressions":
            from analyses.very_busy_expressions import analyze_very_busy_expressions
            result = analyze_very_busy_expressions(cfg)

        elif analysis_type == "pointer_analysis":
            from analyses.pointer_analysis import analyze_program_pointer_parameters
            pointer_results = analyze_program_pointer_parameters(program)
            result = pointer_results[function.name]

        elif analysis_type == "andersen_pointer_analysis":
            from analyses.andersen_pointer_analysis import analyze_andersen
            result = analyze_andersen(program)

        else:
            raise ValueError(
                f"{analysis_type} requires issue findings. "
                "Use visualize_cfg_with_findings instead."
            )

        output_path = os.path.join(
            output_directory,
            f"{function.name}_{analysis_type}"
        )

        generated_files[function.name] = visualize_cfg(
            cfg,
            output_path=output_path,
            analysis_result=result,
            analysis_type=analysis_type
        )

    return generated_files
