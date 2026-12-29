int doubleValue(int x) {
    return x * 2;
}

int calculate(int n) {
    int result = doubleValue(n);
    return result + 5;
}

int main() {
    int a = 10;
    int answer = calculate(a);
    return answer;
}
