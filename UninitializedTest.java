public class UninitializedTest {

    public static int testUninitialized() {
        int x;
        int y = x + 5;
        return y;
    }

    public static int testOneBranch(boolean condition) {
        int result;

        if (condition) {
            result = 10;
        }

        return result;
    }

    public static int testBothBranches(boolean condition) {
        int result;

        if (condition) {
            result = 10;
        } else {
            result = 20;
        }

        return result;
    }

    public static int testInitializedBeforeUse() {
        int value;
        value = 15;
        return value;
    }
}
