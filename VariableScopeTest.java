public class VariableScopeTest {

    public static void test() {

        {
            int x = 10;
            System.out.println(x);
        }

        {
            int x = 20;
            x = 30;
            System.out.println(x);
        }
    }
}
