public class BlockUninitializedTest {

    public static void test(boolean condition) {
        int value;

        if (condition) {
            value = 10;
        } else {
            value = 20;
        }

        System.out.println(value);
    }
}
