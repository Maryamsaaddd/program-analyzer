int main() {
    int x = 10;
    int y = 20;

    int *p = &x, *q = &y;

    int z = *p + *q;

    return z;
}
