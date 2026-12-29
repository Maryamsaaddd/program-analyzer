int increment(int x) {
    return x + 1;
}

int main() {
    int i = 0;
    int total = 0;

    while (i < 5) {
        i++;

        if (i == 2) {
            continue;
        }

        if (i == 4) {
            break;
        }

        total = increment(total);
    }

    return total;
}
