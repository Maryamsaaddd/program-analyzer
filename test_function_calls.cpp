#include <iostream>
using namespace std;

int calculate(int x) {
    return x * 2;
}

int add(int a, int b) {
    return a + b;
}

int main() {
    int a = 5;

    int result = calculate(a);

    result = add(result, 10);

    cout << result;

    return 0;
}
