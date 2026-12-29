int increment(int x) {
    return x + 1;
}

int main() {
    int i = 0;

    while (i < 3) {
        i = increment(i);
    }

    return i;
}
