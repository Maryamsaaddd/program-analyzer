public class NestedScopeTest {

    public static void test() {
        int value = 10;

        {
            value = 20;

            {
                int inner = value + 5;
                System.out.println(inner);
            }

            System.out.println(value);
        }

        value = 30;
        System.out.println(value);
    }
}
