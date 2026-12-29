public class WhileScopeTest {

    public static void test(int count) {
        int total = 0;

        while (count > 0) {
            int current = count;
            total = total + current;
            count--;
            System.out.println(current);
        }

        System.out.println(total);
    }
}
