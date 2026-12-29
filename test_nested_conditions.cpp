int classify(int x) {
    if (x > 0) {
        if (x > 10) {
            return 2;
        }

        return 1;
    }

    return 0;
}

int main() {
    int a = 15;
    int result = classify(a);

    return result;
}
