class Counter {
public:
    Counter& operator++() {
        return *this;
    }

    Counter operator++(int) {
        Counter old = *this;
        return old;
    }
};

int main() {
    int b = 5;
    b++;

    volatile int v = 10;
    v++;

    Counter c;
    c++;

    return 0;
}
