int increment(int x) {
    return x + 1;
}

int main() {
    int total = 0;

    for (int i = 0; i < 3; i++) {
        total = increment(total);
    }

    return total;
}
