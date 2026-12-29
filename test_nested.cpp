#include <iostream>
using namespace std;

int main() {
    int x = 0;

    while (x < 5) {
        if (x < 3) {
            x = x + 1;
        } else {
            x = x + 2;
        }
    }

    cout << x;

    return 0;
}
