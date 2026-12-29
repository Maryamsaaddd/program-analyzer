int first() {
    int x = 10;
    int* p = &x;
    return 0;
}

int second() {
    int y = 20;
    int* p = &y;
    return 0;
}

int main() {
    first();
    second();
    return 0;
}
