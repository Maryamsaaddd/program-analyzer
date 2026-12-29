#include <iostream>
using namespace std;

int main() {
    int x = 0;

    while (x < 10) {
        if (x == 5) {
            break;
        }

        x = x + 1;
    }

    cout << x;

    return 0;
}
