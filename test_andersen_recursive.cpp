void recursive(int* p, int count) {
    if (count > 0) {
        recursive(p, count - 1);
    }
}

int main() {
    int x = 10;
    int* ptr = &x;

    recursive(ptr, 3);

    return 0;
}
