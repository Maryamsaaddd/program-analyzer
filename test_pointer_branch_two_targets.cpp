int main() {
    int x = 10;
    int y = 20;
    int z = 30;

    int* p = &x;

    if (x > 5) {
        p = &y;
    } else {
        p = &z;
    }

    int result = *p;

    return result;
}
