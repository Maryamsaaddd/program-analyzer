int main() {
    int x = 10;
    int y = 20;

    int* p = &x;
    int* q = &y;

    int** pp = &p;

    int* r = *pp;

    *pp = q;

    int* s = *pp;

    return 0;
}
