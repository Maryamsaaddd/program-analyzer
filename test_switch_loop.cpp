#include <iostream>
using namespace std;

int main() {
    int i = 0;

    while (i < 5) {
        switch (i) {
            case 2:
                cout << "Two";
                break;

            case 3:
                cout << "Three";
                break;

            default:
                cout << "Other";
        }

        i = i + 1;
    }

    cout << "Finished";
    return 0;
}
