#include <iostream>
using namespace std;

int main() {
    int sum = 0;

    for (int i = 0; i < 10; i++) {
        if (i == 5) {
            continue;
        }

        sum = sum + i;
    }

    cout << sum;
    return 0;
}
