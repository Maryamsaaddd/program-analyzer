int* getPointer() {
    int x = 10;
    return &x;
}

int main() {
    int* result = getPointer();
    return 0;
}
