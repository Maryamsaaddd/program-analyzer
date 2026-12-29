public class ControlFlowTest {

    public static int calculate(int n) {
        int result = 0;
        int x = 5;

        if (n > 0) {
            result = x + n;
        } else {
            result = x - n;
        }

        while (result < 20) {
            result = result + 1;
        }

        for (int i = 0; i < 3; i++) {
            result = result + i;
        }

        do {
            result = result - 1;
        } while (result > 10);

        return result;
    }
}
