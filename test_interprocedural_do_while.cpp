int increment(int x) {
    return x + 1;
}

int main() {
    int i = 0;
    int total = 0;

    do {
        total = increment(total);
        i++;
    } while (i < 3);

    return total;
}
