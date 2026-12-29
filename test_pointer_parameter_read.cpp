int readValue(int* p) {
    int result = *p;
    return result;
}

int main() {
    int x = 10;
    int* ptr = &x;

    int value = readValue(ptr);

    return value;
}
