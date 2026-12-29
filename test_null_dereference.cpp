int main() {
    int x = 10;

    int* p = nullptr;
    int a = *p;

    int* q = &x;
    int b = *q;

    int* r = nullptr;

    if (r != nullptr) {
        int c = *r;
    }

    int* s = nullptr;

    if (s == nullptr) {
        int d = *s;
    }

    return 0;
}
