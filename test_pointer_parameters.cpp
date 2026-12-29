void update(int* p) {
    p = nullptr;
}

int main() {
    int x = 10;
    int* ptr = &x;

    update(ptr);

    return 0;
}
