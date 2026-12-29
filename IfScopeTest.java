public class IfScopeTest {

    public static void test(boolean condition) {
        int outer = 10;

        if (condition) {
            int inner = 20;
            System.out.println(outer);
            System.out.println(inner);
        }

        System.out.println(outer);
    }
}
