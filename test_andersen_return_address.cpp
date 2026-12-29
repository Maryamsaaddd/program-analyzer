int* getAddress() {
    static int x = 10;
    return &x;
}

int main() {
    int* result = getAddress();
    return 0;
}
