package garbha;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * Generates illustrative cycles for testing the pipeline. These are NOT real patients.
 * The hidden relationships below are assumptions for the demo, not clinical facts.
 */
public final class SyntheticData {

    private SyntheticData() {
    }

    public static List<Case> generate(int count, long seed) {
        Random rnd = new Random(seed);
        List<Case> cases = new ArrayList<>(count);
        for (int i = 0; i < count; i++) {
            double age = round1(22 + rnd.nextDouble() * 20);
            double amh = round1(clamp(2.5 + rnd.nextGaussian() * 1.5, 0.1, 12.0));
            int embryos = 1 + rnd.nextInt(3);
            int grade = 1 + rnd.nextInt(5);
            double endo = round1(clamp(9.0 + rnd.nextGaussian() * 2.0, 5.0, 15.0));

            double logit = 0.8
                    - 0.12 * (age - 30)
                    + 0.25 * (amh - 2.5)
                    + 0.35 * (grade - 3)
                    + 0.10 * (endo - 9.0);
            boolean success = rnd.nextDouble() < sigmoid(logit);

            cases.add(new Case(new Patient(age, amh, embryos, grade, endo), success));
        }
        return cases;
    }

    private static double sigmoid(double z) {
        return 1.0 / (1.0 + Math.exp(-z));
    }

    private static double clamp(double v, double lo, double hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    private static double round1(double v) {
        return Math.round(v * 10.0) / 10.0;
    }
}