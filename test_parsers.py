from parsers.cpp_parser import parse_cpp
from parsers.java_parser import parse_java

print("\n========== C++ PARSER ==========")

cpp_result = parse_cpp("samples/cpp/test.cpp")

print("Language:", cpp_result.language)

for function in cpp_result.functions:
    print("\nFunction:", function.name)

    for statement in function.statements:
        print(statement.to_dict())


print("\n========== JAVA PARSER ==========")

java_result = parse_java("samples/java/Test.java")

print("Language:", java_result["language"])

for function in java_result["functions"]:
    print("\nMethod:", function["name"])

    for node in function["nodes"]:
        print(node)


print("\n========== PARSER TEST COMPLETED ==========")
