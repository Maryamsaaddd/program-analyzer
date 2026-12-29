int main() {
    int x = 10;
    int y = 20;

    int* p = &x;

    int i = 0;

    while (i < 2) {
        p = &y;
        i++;
    }

    int z = *p;

    return z;
}
