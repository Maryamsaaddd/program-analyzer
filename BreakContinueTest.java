public class BreakContinueTest {

    public static int testWhile(int n) {
        int result = 0;

        while (n > 0) {
            n = n - 1;

            if (n == 5) {
                continue;
            }

            if (n == 2) {
                break;
            }

            result = result + n;
        }

        return result;
    }

    public static int testFor() {
        int result = 0;

        for (int i = 0; i < 10; i++) {
            if (i == 3) {
                continue;
            }

            if (i == 7) {
                break;
            }

            result = result + i;
        }

        return result;
    }
}
