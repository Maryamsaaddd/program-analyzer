int check(int x) {
    if (x > 0) {
        return 1;
    }

    return 0;
}

int main() {
    int a = -5;
    int result = check(a);

    return result;
}
