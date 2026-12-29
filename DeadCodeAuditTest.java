public class DeadCodeAuditTest {

    public static int testDeadCode() {
        int x = 10;
        x = 20;

        int unused = 50;

        int y = 5;
        int z = y + 10;

        return z;
    }

    public static int testUsedAssignment() {
        int value = 10;
        value = value + 5;

        return value;
    }
}
