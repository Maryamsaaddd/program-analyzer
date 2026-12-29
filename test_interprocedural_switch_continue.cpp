int increment(int x) {
    return x + 1;
}

int main() {
    int i = 0;
    int total = 0;

    while (i < 5) {
        i++;

        switch (i) {
            case 2:
                continue;

            default:
                total = increment(total);
                break;
        }
    }

    return total;
}
