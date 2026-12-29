public class NestedSwitchTest {
    public static int test(int outer, int inner) {
        int result = 0;

        switch (outer) {
            case 1:
                result = 10;
                switch (inner) {
                    case 2:
                        result = 20;
                        break;
                    default:
                        result = 30;
                }
                break;
            case 3:
                result = 40;
                break;
            default:
                result = 50;
        }

        return result;
    }
}
