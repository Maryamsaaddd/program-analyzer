int increment(int x) {
    return x + 1;
}

int main() {
    int i = 0;
    int total = 0;

    while (i < 2) {
        int j = 0;

        while (j < 2) {
            total = increment(total);
            j = j + 1;
        }

        i = i + 1;
    }

    return total;
}
