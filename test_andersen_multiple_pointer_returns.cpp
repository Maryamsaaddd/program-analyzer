int* getPointer(int* p) {
    return p;
}

int main() {
    int x = 10;
    int y = 20;

    int* first = &x;
    int* second = &y;

    int* result1 = getPointer(first);
    int* result2 = getPointer(second);

    return 0;
}
