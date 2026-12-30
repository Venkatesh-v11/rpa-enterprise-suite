package garbha;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;

public final class Main {

    private static final long SEED = 42L;

    public static void main(String[] args) {
        System.out.println("Garbha Analytics: IVF Outcome Prediction");
        System.out.println("DEMO ONLY. Synthetic data. Not for clinical use.");
        System.out.println();

        List<Case> all = new ArrayList<>(SyntheticData.generate(2000, SEED));
        Collections.shuffle(all, new Random(SEED));
        int cut = (int) (all.size() * 0.8);
        List<Case> train = new ArrayList<>(all.subList(0, cut));
        List<Case> test = new ArrayList<>(all.subList(cut, all.size()));

        long successes = all.stream().filter(Case::successful).count();
        System.out.printf("Cycles: %d (train %d, test %d)%n", all.size(), train.size(), test.size());
        System.out.printf("Overall success rate: %.1f%%%n%n", 100.0 * successes / all.size());

        IvfOutcomeModel model = new IvfOutcomeModel(0.1, 2000, 0.001);
        model.train(train);

        System.out.println("Feature influence (standardized weights):");
        double[] w = model.standardizedWeights();
        for (int j = 0; j < w.length; j++) {
            String direction = Math.abs(w[j]) < 0.05 ? "little effect"
                    : (w[j] > 0 ? "raises predicted success" : "lowers predicted success");
            System.out.printf("  %-22s %+.3f  (%s)%n", Patient.FEATURE_NAMES[j], w[j], direction);
        }
        System.out.println();

        Evaluation.Confusion c = Evaluation.confusion(model, test, 0.5);
        System.out.println("Held-out test results (threshold 0.5):");
        System.out.printf("  Accuracy:  %.1f%%%n", 100.0 * c.accuracy());
        System.out.printf("  Precision: %.1f%%%n", 100.0 * c.precision());
        System.out.printf("  Recall:    %.1f%%%n", 100.0 * c.recall());
        System.out.printf("  ROC AUC:   %.3f (0.5 is chance, 1.0 is perfect)%n", Evaluation.auc(model, test));
        System.out.printf("  Confusion: TP=%d TN=%d FP=%d FN=%d%n%n", c.tp(), c.tn(), c.fp(), c.fn());

        System.out.println("Example predictions (illustrative inputs):");
        List<Patient> examples = List.of(
                new Patient(29.5, 3.2, 1, 4, 10.5),
                new Patient(33.0, 2.1, 1, 3, 9.0),
                new Patient(38.0, 0.9, 2, 2, 7.0)
        );
        for (Patient p : examples) {
            double prob = model.predict(p);
            System.out.printf("  Age %.1f, AMH %.1f, grade %d, endometrium %.1f mm -> %.1f%% (%s)%n",
                    p.age(), p.amh(), p.embryoGrade(), p.endometriumMm(), 100.0 * prob, band(prob));
        }
        System.out.println();
        System.out.println("Predictions estimate likelihood from past patterns. They do not replace clinical judgment.");
    }

    private static String band(double p) {
        if (p >= 0.6) return "higher predicted chance";
        if (p >= 0.4) return "moderate predicted chance";
        return "lower predicted chance";
    }
}