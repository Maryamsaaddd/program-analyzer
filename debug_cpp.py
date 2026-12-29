import clang.cindex

index = clang.cindex.Index.create()

tu = index.parse(
    "samples/cpp/test.cpp",
    args=["-std=c++17"]
)

def show_nodes(cursor, level=0):
    print(
        "  " * level,
        cursor.kind.name,
        repr(cursor.spelling),
        "Line:", cursor.location.line
    )

    for child in cursor.get_children():
        show_nodes(child, level + 1)

for cursor in tu.cursor.get_children():
    if cursor.spelling == "main":
        show_nodes(cursor)
