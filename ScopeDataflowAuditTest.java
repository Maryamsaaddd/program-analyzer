public class ScopeDataflowAuditTest {

    public static void test(boolean condition) {

        if (condition) {
            int value = 10;
            System.out.println(value);
        }

        {
            int value = 20;
            System.out.println(value);
        }
    }
}
