int* getPointer(int* p) {
    return p;
}

int main() {
    int x = 10;
    int* ptr = &x;
    int* result = getPointer(ptr);

    return 0;
}
