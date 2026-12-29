
int initialized_parameter(int p) {
    int x = p;
    return x;
}

int both_branches(bool condition) {
    int x;

    if (condition) {
        x = 10;
    } else {
        x = 20;
    }

    return x;
}

int one_branch(bool condition) {
    int x;

    if (condition) {
        x = 10;
    }

    return x;
}

int assigned_before_use() {
    int x;
    x = 40;

    return x;
}

int loop_initialization(bool condition) {
    int x;

    while (condition) {
        x = 50;
    }

    return x;
}
