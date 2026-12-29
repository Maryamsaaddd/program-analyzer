public class CallGraphTest {

    public static int add(int a, int b) {
        return a + b;
    }

    public static int multiply(int x, int y) {
        return x * y;
    }

    public static int calculate(int n) {
        int sum = add(n, 10);
        int result = multiply(sum, 2);
        return result;
    }

    public static void main(String[] args) {
        int answer = calculate(5);
        System.out.println(answer);
    }
}
