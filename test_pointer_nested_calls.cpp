void second(int* p) {
    int value = *p;
}

void first(int* q) {
    second(q);
}

int main() {
    int x = 10;
    int* ptr = &x;

    first(ptr);

    return 0;
}
