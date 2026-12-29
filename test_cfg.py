from parsers.cpp_parser import parse_cpp
from cfg.cfg_builder import build_cfg


# Parse the C++ program
program = parse_cpp("samples/cpp/test.cpp")

# Build CFG for each function
for function in program.functions:

    cfg = build_cfg(function)

    print("\n========== CONTROL FLOW GRAPH ==========")

    print("\nFunction:", cfg.function_name)

    print("\nNODES:")

    for node in cfg.nodes:
        print(
            f"Node {node.id}: "
            f"{node.type} - {node.label}"
        )

    print("\nEDGES:")

    for edge in cfg.edges:
        print(
            f"{edge.source} -> {edge.target}"
        )