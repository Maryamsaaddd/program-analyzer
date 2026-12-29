struct Data {
    int value;
};

int test_parameter(int* p) {
    return *p;
}

int main() {
    Data object;
    Data* p = &object;

    int first = p->value;

    int* q = nullptr;
    int* r = q;
    int second = *r;

    int* s = nullptr;

    if (s == nullptr) {
        int a = *s;
    } else {
        s = &first;
        int b = *s;
    }

    int* t = nullptr;
    t = &first;
    int c = *t;

    return 0;
}
