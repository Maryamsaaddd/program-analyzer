int calculate(int x) {
    return x * 2;
}

int add(int a, int b) {
    return a + b;
}

int multiply(int x, int y) {
    return x * y;
}

int main() {
    int a = 5;
    int result = 0;

    if (a > 0) {
        result = calculate(a);
    }

    while (result < 100) {
        result = add(result, 10);
    }

    for (int i = 0; i < 2; i++) {
        result = multiply(result, i);
    }

    return result;
}
