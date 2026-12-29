class Student {
    public String getName() {
        return "Maryam";
    }
}

public class ReferenceAnalysisTest {

    public static void testAliases() {
        Student first = new Student();
        Student second = first;
        second.getName();
    }

    public static void testNull() {
        Student student = null;
        student.getName();
    }

    public static void testNullAssignment() {
        Student student = new Student();
        student = null;
        student.getName();
    }

    public static void testNullCheck(Student student) {
        if (student != null) {
            student.getName();
        }
    }
}
