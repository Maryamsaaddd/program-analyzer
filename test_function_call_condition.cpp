int getValue() {
    return 15;
}

int classify(int x) {
    if (x > 10) {
        return 1;
    }

    return 0;
}

int main() {
    int result = classify(getValue());
    return result;
}
