int multiply(int x, int y) {
    return x * y;
}

int main() {
    int total = 0;

    for (int i = 1; i <= 2; i++) {
        for (int j = 1; j <= 2; j++) {
            total = total + multiply(i, j);
        }
    }

    return total;
}
