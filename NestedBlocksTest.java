public class NestedBlocksTest {

    public static int test(int input) {
        int result = 0;

        {
            int first = input + 1;
            result = first;

            {
                int second = first + 2;
                result = second;
            }

            result = result + 3;
        }

        return result;
    }
}
