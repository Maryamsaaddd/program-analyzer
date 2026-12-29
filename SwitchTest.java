public class SwitchTest {

    public static int getValue(int option) {
        int result = 0;

        switch (option) {
            case 1:
                result = 10;
                break;

            case 2:
                result = 20;
                break;

            case 3:
                result = 30;

            default:
                result = result + 5;
        }

        return result;
    }
}
