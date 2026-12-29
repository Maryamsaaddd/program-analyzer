int main() {
    int x = 10;
    int y = 20;

    int* p = &x;

    if (x > 5) {
        p = &y;
    }

    int z = *p;

    return z;
}
