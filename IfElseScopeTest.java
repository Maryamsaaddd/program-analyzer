public class IfElseScopeTest {

    public static void test(boolean condition) {

        if (condition) {
            int value = 10;
            System.out.println(value);
        } else {
            int value = 20;
            System.out.println(value);
        }
    }
}
