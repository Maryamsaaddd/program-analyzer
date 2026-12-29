public class SiblingScopeUninitializedTest {

    public static void test() {

        {
            int x = 10;
            System.out.println(x);
        }

        {
            int x;
            System.out.println(x);
        }
    }
}
