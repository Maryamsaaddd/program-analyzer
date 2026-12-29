public class DataflowRegressionTest {

    public static void bothBranches(boolean condition) {
        int value;

        if (condition) {
            value = 10;
        } else {
            value = 20;
        }

        System.out.println(value);
    }

    public static void oneBranch(boolean condition) {
        int value;

        if (condition) {
            value = 10;
        }

        System.out.println(value);
    }
}
