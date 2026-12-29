#include <iostream>
using namespace std;

int main() {
    int x = 2;

    switch (x) {
        case 1:
        case 2:
            cout << "One or Two";
            break;

        default:
            cout << "Other";

        case 3:
            cout << "Three";
            break;
    }

    cout << "Finished";
    return 0;
}
