int square(int x) {
    return x * x;
}

int doubleValue(int x) {
    return x * 2;
}

int main() {
    int a = 5;
    int result = doubleValue(square(a));

    return result;
}
