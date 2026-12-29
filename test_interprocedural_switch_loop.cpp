int increment(int x) {
    return x + 1;
}

int main() {
    int i = 0;
    int total = 0;

    while (i < 3) {
        i++;

        switch (i) {
            case 1:
                total = increment(total);
                break;

            case 2:
                total = increment(total);
                break;

            default:
                total = increment(total);
        }
    }

    return total;
}
