int calculate(int x) {
    return x + 1;
}

int main() {
    int choice = 1;
    int result = 0;

    switch (choice) {
        case 1:
            result = calculate(10);

        case 2:
            result = calculate(result);

        default:
            result = calculate(result);
    }

    return result;
}
