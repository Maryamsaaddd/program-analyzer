from parsers.cpp_parser import parse_cpp

program = parse_cpp("samples/cpp/test.cpp")

print("\n========== C++ INTERMEDIATE REPRESENTATION ==========")

for function in program.functions:

    print("\nFunction:", function.name)

    for statement in function.statements:

        print("\nLine:", statement.line)
        print("Type:", statement.type)
        print("Code:", statement.code)
        print("Definitions:", statement.definitions)
        print("Uses:", statement.uses)
