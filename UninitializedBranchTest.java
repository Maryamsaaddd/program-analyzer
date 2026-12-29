public class UninitializedBranchTest {

    public static void test(boolean condition) {
        int value;

        if (condition) {
            value = 10;
        }

        System.out.println(value);
    }
}
