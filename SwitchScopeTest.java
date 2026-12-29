public class SwitchScopeTest {

    public static void test(int option) {
        int result = 0;

        switch (option) {
            case 1: {
                int value = 10;
                result = value;
                break;
            }

            case 2: {
                int value = 20;
                result = value;
                break;
            }

            default:
                result = -1;
        }

        System.out.println(result);
    }
}
