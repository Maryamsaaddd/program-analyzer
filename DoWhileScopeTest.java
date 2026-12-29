public class DoWhileScopeTest {

    public static void test(int count) {
        int total = 0;

        do {
            int current = count;
            total = total + current;
            count--;
            System.out.println(current);
        } while (count > 0);

        System.out.println(total);
    }
}
