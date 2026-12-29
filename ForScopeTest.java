public class ForScopeTest {

    public static void test() {
        int total = 0;

        for (int i = 0; i < 5; i++) {
            total = total + i;
            System.out.println(i);
        }

        int i = 100;
        System.out.println(i);
        System.out.println(total);
    }
}
