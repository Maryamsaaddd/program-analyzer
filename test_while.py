from parsers.cpp_parser import parse_cpp
from cfg.cfg_builder import build_cfg


program = parse_cpp("samples/cpp/test_while.cpp")

for function in program.functions:

    cfg = build_cfg(function)

    print("\n========== WHILE LOOP CONTROL FLOW GRAPH ==========")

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
            f"{edge.source} -> {edge.target} "
            f"{edge.label}"
        )