import argparse
import json
import os
import sys

from parsers.cpp_parser import parse_cpp
from parsers.java_parser import parse_java
from cfg.cfg_builder import build_cfg

from analyses.call_graph import build_call_graph

from analyses.reaching_definitions import analyze_reaching_definitions
from analyses.live_variables import analyze_live_variables
from analyses.available_expressions import analyze_available_expressions
from analyses.very_busy_expressions import analyze_very_busy_expressions
from analyses.pointer_analysis import analyze_program_pointer_parameters
from analyses.andersen_pointer_analysis import analyze_andersen
from analyses.null_dereference import analyze_null_dereferences
from analyses.dead_code import analyze_dead_code
from analyses.redundant_definitions import analyze_redundant_definitions
from analyses.uninitialized_variables import analyze_uninitialized_variables
from analyses.dangling_pointer import analyze_dangling_pointer_returns

from analyses.java_reference_analysis import analyze_java_references
from analyses.java_null_dereference import analyze_java_null_dereferences

from visualization.graph_visualizer import (
    visualize_cfg,
    visualize_cfg_with_analysis,
    visualize_cfg_with_findings
)


CPP_SUPPORTED_ANALYSES = [
    "reaching_definitions",
    "live_variables",
    "available_expressions",
    "very_busy_expressions",
    "pointer_analysis",
    "andersen_pointer_analysis",
    "null_dereference",
    "dead_code",
    "redundant_definitions",
    "uninitialized_variables",
    "dangling_pointer"
]


JAVA_SUPPORTED_ANALYSES = [
    "reaching_definitions",
    "live_variables",
    "available_expressions",
    "very_busy_expressions",
    "dead_code",
    "redundant_definitions",
    "uninitialized_variables",
    "java_reference_analysis",
    "java_null_dereference"
]


SUPPORTED_ANALYSES = CPP_SUPPORTED_ANALYSES + [
    "java_reference_analysis",
    "java_null_dereference"
]


ISSUE_ANALYSES = {
    "null_dereference",
    "uninitialized_variables",
    "dead_code",
    "redundant_definitions",
    "dangling_pointer"
}


JAVA_ISSUE_ANALYSES = {
    "uninitialized_variables",
    "dead_code",
    "redundant_definitions",
    "java_null_dereference"
}


def save_json(data, output_path):
    """Save analysis results as formatted JSON."""

    directory = os.path.dirname(output_path)

    if directory:
        os.makedirs(directory, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, default=str)

    print(f"JSON saved: {output_path}")


def print_findings(function_name, findings, analysis_name):
    """Print findings for one function."""

    print(
        f"  {function_name}: {len(findings)} "
        f"{analysis_name} finding(s)"
    )

    for finding in findings:

        line = getattr(finding, "line", "?")

        message = (
            getattr(finding, "message", None)
            or getattr(finding, "reason", None)
            or "Potential issue detected"
        )

        variable = getattr(finding, "variable", None)
        severity = getattr(finding, "severity", None)

        details = f"Line {line}:"

        if severity:
            details += f" {str(severity).upper()} -"

        if variable:
            details += f" {variable} -"

        print(f"    {details} {message}")


def analyze_cpp(file_path, output_directory, selected_analysis, visualize):
    """Run the complete analysis pipeline for a C++ program."""

    print("\n========== C++ PROGRAM ANALYZER ==========\n")

    os.makedirs(output_directory, exist_ok=True)

    print("[1/6] Parsing C++ source code...")

    program = parse_cpp(file_path)

    print("Parsing completed.")
    print("Functions found:", len(program.functions))

    save_json(
        program.to_dict(),
        os.path.join(output_directory, "ir.json")
    )

    print("\n[2/6] Building Control Flow Graphs...")

    cfgs = {}

    for function in program.functions:
        cfg = build_cfg(function)
        cfgs[function.name] = cfg

        print(
            f"  {function.name}: "
            f"{len(cfg.nodes)} nodes, "
            f"{len(cfg.edges)} edges"
        )

    save_json(
        {
            name: cfg.to_dict()
            for name, cfg in cfgs.items()
        },
        os.path.join(output_directory, "cfg.json")
    )

    print("\n[3/6] Building Call Graph...")

    call_graph = build_call_graph(program)

    print("Call graph nodes:", len(call_graph.nodes))
    print("Call graph edges:", len(call_graph.edges))

    save_json(
        call_graph.to_dict(),
        os.path.join(output_directory, "call_graph.json")
    )

    print("\n[4/6] Running Dataflow Analyses...")

    analysis_functions = {
        "reaching_definitions": analyze_reaching_definitions,
        "live_variables": analyze_live_variables,
        "available_expressions": analyze_available_expressions,
        "very_busy_expressions": analyze_very_busy_expressions,
        "dead_code": analyze_dead_code,
        "redundant_definitions": analyze_redundant_definitions
    }

    requested_analyses = (
        CPP_SUPPORTED_ANALYSES
        if selected_analysis == "all"
        else [selected_analysis]
    )

    unsupported = [
        name for name in requested_analyses
        if name not in CPP_SUPPORTED_ANALYSES
    ]

    if unsupported:
        print("\nC++ compatibility notice:")

        for name in unsupported:
            print(
                f"  Skipping {name}: "
                "this analysis is currently implemented for Java only."
            )

    analyses_to_run = [
        name for name in requested_analyses
        if name in CPP_SUPPORTED_ANALYSES
    ]

    analysis_results = {}
    issue_findings = {}

    # Flow-sensitive pointer analysis.
    if "pointer_analysis" in analyses_to_run:

        print("\n  Running flow-sensitive pointer analysis...")

        pointer_results = analyze_program_pointer_parameters(program)

        analysis_results["pointer_analysis"] = {
            function_name: result.to_dict()
            for function_name, result in pointer_results.items()
        }

        print("  Flow-sensitive pointer analysis completed.")

    # Andersen's inclusion-based pointer analysis.
    if "andersen_pointer_analysis" in analyses_to_run:

        print("\n  Running Andersen pointer analysis...")

        andersen_result = analyze_andersen(program)

        analysis_results["andersen_pointer_analysis"] = (
            andersen_result.to_dict()
        )

        print("  Andersen pointer analysis completed.")

    # Null-dereference analysis.
    if "null_dereference" in analyses_to_run:

        print("\n  Running null-dereference analysis...")

        null_results = {}

        for function in program.functions:

            cfg = cfgs[function.name]

            result = analyze_null_dereferences(
                cfg,
                parameters=function.parameters
            )

            null_results[function.name] = result.to_dict()

            issue_findings.setdefault(
                "null_dereference", {}
            )[function.name] = result.findings

            print_findings(
                function.name,
                result.findings,
                "null-dereference"
            )

        analysis_results["null_dereference"] = null_results

        print("  Null-dereference analysis completed.")

    # Uninitialized-variable analysis.
    if "uninitialized_variables" in analyses_to_run:

        print("\n  Running uninitialized-variable analysis...")

        uninitialized_results = {}

        for function in program.functions:

            cfg = cfgs[function.name]

            result = analyze_uninitialized_variables(
                cfg,
                parameters=function.parameters
            )

            uninitialized_results[function.name] = result.to_dict()

            issue_findings.setdefault(
                "uninitialized_variables", {}
            )[function.name] = result.findings

            print_findings(
                function.name,
                result.findings,
                "uninitialized-variable"
            )

        analysis_results["uninitialized_variables"] = (
            uninitialized_results
        )

        print("  Uninitialized-variable analysis completed.")

    # Dangling-pointer analysis.
    if "dangling_pointer" in analyses_to_run:

        print("\n  Running dangling-pointer analysis...")

        dangling_result = analyze_dangling_pointer_returns(program)

        analysis_results["dangling_pointer"] = (
            dangling_result.to_dict()
        )

        issue_findings["dangling_pointer"] = {
            function.name: []
            for function in program.functions
        }

        for finding in dangling_result.findings:
            issue_findings["dangling_pointer"].setdefault(
                finding.function_name, []
            ).append(finding)

        print(
            "  Dangling-pointer findings:",
            len(dangling_result.findings)
        )

        for finding in dangling_result.findings:
            print(
                f"    Line {finding.line}: "
                f"{finding.severity} - "
                f"{finding.function_name}(): "
                f"{finding.message}"
            )

        print("  Dangling-pointer analysis completed.")

    # Intraprocedural data-flow and code-quality analyses.
    for analysis_name in analyses_to_run:

        if analysis_name in (
            "pointer_analysis",
            "andersen_pointer_analysis",
            "null_dereference",
            "uninitialized_variables",
            "dangling_pointer"
        ):
            continue

        print(f"\n  Running {analysis_name}...")

        function_results = {}

        for function_name, cfg in cfgs.items():

            result = analysis_functions[analysis_name](cfg)

            function_results[function_name] = result.to_dict()

            if analysis_name in ISSUE_ANALYSES:
                issue_findings.setdefault(
                    analysis_name, {}
                )[function_name] = result.findings

                print_findings(
                    function_name,
                    result.findings,
                    analysis_name.replace("_", "-")
                )

        analysis_results[analysis_name] = function_results

        print(f"  {analysis_name} completed.")

    save_json(
        analysis_results,
        os.path.join(output_directory, "analysis_results.json")
    )

    # Visualization.
    print("\n[5/6] Generating Visualizations...")

    if visualize:

        print("\n  Generating standard CFGs...")

        for function_name, cfg in cfgs.items():

            output_path = os.path.join(
                output_directory,
                "cfg",
                function_name
            )

            generated = visualize_cfg(
                cfg,
                output_path=output_path
            )

            print(f"    {function_name}: {generated}")

        annotated_analyses = {
            "reaching_definitions",
            "live_variables",
            "available_expressions",
            "very_busy_expressions",
            "pointer_analysis",
            "andersen_pointer_analysis"
        }

        for analysis_name in analyses_to_run:

            if analysis_name not in annotated_analyses:
                continue

            print(f"\n  Visualizing {analysis_name}...")

            generated = {}

            for function in program.functions:

                function_name = function.name
                cfg = cfgs[function_name]

                if analysis_name == "reaching_definitions":
                    result = analyze_reaching_definitions(cfg)

                elif analysis_name == "live_variables":
                    result = analyze_live_variables(cfg)

                elif analysis_name == "available_expressions":
                    result = analyze_available_expressions(cfg)

                elif analysis_name == "very_busy_expressions":
                    result = analyze_very_busy_expressions(cfg)

                elif analysis_name == "pointer_analysis":
                    result = analyze_program_pointer_parameters(program)[
                        function_name
                    ]

                else:
                    result = analyze_andersen(program)

                output_path = os.path.join(
                    output_directory,
                    "analysis",
                    analysis_name,
                    function_name
                )

                generated[function_name] = visualize_cfg_with_analysis(
                    cfg,
                    result,
                    analysis_name,
                    output_path=output_path
                )

            for function_name, path in generated.items():
                print(f"    {function_name}: {path}")

        # Issue-highlighted diagrams.
        for analysis_name in analyses_to_run:

            if analysis_name not in ISSUE_ANALYSES:
                continue

            print(f"\n  Visualizing {analysis_name}...")

            function_findings = issue_findings.get(
                analysis_name, {}
            )

            for function_name, cfg in cfgs.items():

                findings = function_findings.get(
                    function_name, []
                )

                output_path = os.path.join(
                    output_directory,
                    "analysis",
                    analysis_name,
                    function_name
                )

                generated = visualize_cfg_with_findings(
                    cfg,
                    findings,
                    analysis_name,
                    output_path=output_path
                )

                print(
                    f"    {function_name}: {generated} "
                    f"({len(findings)} finding(s))"
                )

    else:
        print("Visualization skipped.")

    print("\n[6/6] Analysis completed.")

    print("\n========== SUMMARY ==========")
    print("Language: C++")
    print("Functions analyzed:", len(program.functions))
    print("Analyses executed:", ", ".join(analyses_to_run))
    print("Java-specific analyses skipped:", ", ".join(unsupported) or "None")
    print("Output directory:", output_directory)
    print("\n========== SUCCESS ==========\n")


def analyze_java(file_path, output_directory, selected_analysis, visualize):
    """Run the supported CFG and data-flow analyses for Java programs."""

    print("\n========== JAVA PROGRAM ANALYZER ==========\n")

    os.makedirs(output_directory, exist_ok=True)

    print("[1/6] Parsing Java source code...")

    program = parse_java(file_path)

    print("Parsing completed.")
    print("Methods found:", len(program.functions))

    save_json(
        program.to_dict(),
        os.path.join(output_directory, "ir.json")
    )

    print("\n[2/6] Building Control Flow Graphs...")

    cfgs = {}

    for function in program.functions:
        cfg = build_cfg(function)
        cfgs[function.name] = cfg

        print(
            f"  {function.name}: "
            f"{len(cfg.nodes)} nodes, "
            f"{len(cfg.edges)} edges"
        )

    save_json(
        {
            name: cfg.to_dict()
            for name, cfg in cfgs.items()
        },
        os.path.join(output_directory, "cfg.json")
    )

    print("\n[3/6] Building Call Graph...")

    call_graph = build_call_graph(program)

    print("Call graph nodes:", len(call_graph.nodes))
    print("Call graph edges:", len(call_graph.edges))

    save_json(
        call_graph.to_dict(),
        os.path.join(output_directory, "call_graph.json")
    )

    requested_analyses = (
        SUPPORTED_ANALYSES
        if selected_analysis == "all"
        else [selected_analysis]
    )

    unsupported = [
        name for name in requested_analyses
        if name not in JAVA_SUPPORTED_ANALYSES
    ]

    if unsupported:
        print("\nJava-specific compatibility notice:")

        for name in unsupported:
            print(
                f"  Skipping {name}: "
                "this analysis is currently implemented for C++ only."
            )

    analyses_to_run = [
        name for name in requested_analyses
        if name in JAVA_SUPPORTED_ANALYSES
    ]

    print("\n[4/6] Running Java Analyses...")

    analysis_functions = {
        "reaching_definitions": analyze_reaching_definitions,
        "live_variables": analyze_live_variables,
        "available_expressions": analyze_available_expressions,
        "very_busy_expressions": analyze_very_busy_expressions,
        "dead_code": analyze_dead_code,
        "redundant_definitions": analyze_redundant_definitions
    }

    analysis_results = {}
    issue_findings = {}

    for analysis_name in analyses_to_run:

        print(f"\n  Running {analysis_name}...")

        function_results = {}

        for function in program.functions:

            function_name = function.name
            cfg = cfgs[function_name]

            if analysis_name == "uninitialized_variables":

                result = analyze_uninitialized_variables(
                    cfg,
                    parameters=function.parameters
                )

            elif analysis_name == "java_reference_analysis":

                result = analyze_java_references(
                    cfg,
                    parameters=function.parameters
                )

            elif analysis_name == "java_null_dereference":

                result = analyze_java_null_dereferences(
                    cfg,
                    parameters=function.parameters
                )

                issue_findings.setdefault(
                    analysis_name, {}
                )[function_name] = result.findings

                print_findings(
                    function_name,
                    result.findings,
                    "java-null-dereference"
                )

            else:
                result = analysis_functions[analysis_name](cfg)

            function_results[function_name] = result.to_dict()

            if analysis_name in {
                "uninitialized_variables",
                "dead_code",
                "redundant_definitions"
            }:

                issue_findings.setdefault(
                    analysis_name, {}
                )[function_name] = result.findings

                print_findings(
                    function_name,
                    result.findings,
                    analysis_name.replace("_", "-")
                )

        analysis_results[analysis_name] = function_results

        print(f"  {analysis_name} completed.")

    save_json(
        analysis_results,
        os.path.join(output_directory, "analysis_results.json")
    )

    print("\n[5/6] Generating Java Visualizations...")

    if visualize:

        print("\n  Generating standard CFGs...")

        for function_name, cfg in cfgs.items():

            output_path = os.path.join(
                output_directory,
                "cfg",
                function_name
            )

            generated = visualize_cfg(
                cfg,
                output_path=output_path
            )

            print(f"    {function_name}: {generated}")

        annotated_analyses = {
            "reaching_definitions",
            "live_variables",
            "available_expressions",
            "very_busy_expressions"
        }

        for analysis_name in analyses_to_run:

            if analysis_name not in annotated_analyses:
                continue

            print(f"\n  Visualizing {analysis_name}...")

            for function in program.functions:

                function_name = function.name
                cfg = cfgs[function_name]

                result = analysis_functions[analysis_name](cfg)

                output_path = os.path.join(
                    output_directory,
                    "analysis",
                    analysis_name,
                    function_name
                )

                generated = visualize_cfg_with_analysis(
                    cfg,
                    result,
                    analysis_name,
                    output_path=output_path
                )

                print(f"    {function_name}: {generated}")

        for analysis_name in analyses_to_run:

            if analysis_name not in JAVA_ISSUE_ANALYSES:
                continue

            print(f"\n  Visualizing {analysis_name}...")

            function_findings = issue_findings.get(
                analysis_name, {}
            )

            for function_name, cfg in cfgs.items():

                findings = function_findings.get(
                    function_name, []
                )

                output_path = os.path.join(
                    output_directory,
                    "analysis",
                    analysis_name,
                    function_name
                )

                generated = visualize_cfg_with_findings(
                    cfg,
                    findings,
                    analysis_name,
                    output_path=output_path
                )

                print(
                    f"    {function_name}: {generated} "
                    f"({len(findings)} finding(s))"
                )

    else:
        print("Visualization skipped.")

    print("\n[6/6] Java analysis completed.")

    print("\n========== SUMMARY ==========")
    print("Language: Java")
    print("Methods analyzed:", len(program.functions))
    print("Analyses executed:", ", ".join(analyses_to_run) or "None")
    print("C++-specific analyses skipped:", ", ".join(unsupported) or "None")
    print("Output directory:", output_directory)
    print("\n========== SUCCESS ==========\n")


def main():

    parser = argparse.ArgumentParser(
        description="Static Program Analyzer"
    )

    parser.add_argument(
        "file",
        help="Path to the C++ or Java source file"
    )

    parser.add_argument(
        "--analysis",
        choices=SUPPORTED_ANALYSES + ["all"],
        default="all",
        help="Select the analysis to execute (default: all)"
    )

    parser.add_argument(
        "--output",
        default="output/results",
        help="Output directory (default: output/results)"
    )

    parser.add_argument(
        "--no-visualization",
        action="store_true",
        help="Skip CFG visualization"
    )

    args = parser.parse_args()

    file_path = args.file

    if not os.path.isfile(file_path):
        print(f"ERROR: File not found: {file_path}")
        sys.exit(1)

    extension = os.path.splitext(file_path)[1].lower()

    try:

        if extension == ".cpp":

            analyze_cpp(
                file_path,
                args.output,
                args.analysis,
                not args.no_visualization
            )

        elif extension == ".java":

            analyze_java(
                file_path,
                args.output,
                args.analysis,
                not args.no_visualization
            )

        else:
            print("ERROR: Unsupported file extension.")
            print("Supported extensions: .cpp and .java")
            sys.exit(1)

    except Exception as error:
        print("\nERROR: Analysis failed.")
        print(f"Reason: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
