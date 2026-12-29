int calculate(int x) {
    return x * 2;
}

int main() {
    int choice = 2;
    int result = 0;

    switch (choice) {
        case 1:
            result = calculate(10);
            break;

        case 2:
            result = calculate(20);
            break;

        default:
            result = calculate(5);
    }

    return result;
}
