#include <iostream>
using namespace std;

int main() {
    int sum = 0;

    for (int i = 0; i < 3; i++) {
        for (int j = 0; j < 3; j++) {
            if (i == j) {
                sum = sum + 1;
            } else {
                sum = sum + 2;
            }
        }
    }

    cout << sum;

    return 0;
}
