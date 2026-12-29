void readValue(int* p) {
    int value = *p;
}

int main() {
    int x = 10;
    int y = 20;

    int* p1 = &x;
    int* p2 = &y;

    readValue(p1);
    readValue(p2);

    return 0;
}
