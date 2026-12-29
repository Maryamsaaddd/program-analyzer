public class TypeExtractionTest {

    public static void testTypes(Student student) {
        int age = 20;
        double salary = 5000.5;
        boolean active = true;
        String name = "Maryam";
        Student another = student;

        int[] numbers = new int[5];
        Student[] students = new Student[3];

        for (int i = 0; i < 10; i++) {
            age = age + i;
        }
    }
}

class Student {
}
