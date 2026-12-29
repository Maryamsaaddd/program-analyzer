#include <cstddef>

int main() {
    int x = 10;
    int y = 20;

    int* p = &x;
    int* q = &y;

    p = NULL;
    q = 0;

    return 0;
}
