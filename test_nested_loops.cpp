#include <iostream>
using namespace std;

int main() {
    int sum = 0;

    for (int i = 0; i < 3; i++) {
        for (int j = 0; j < 2; j++) {
            sum = sum + 1;
        }
    }

    cout << sum;

    return 0;
}
