package garbha;

import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Random;

public final class Main {

    private static final long SEED = 42L;
    private static final double LEARNING_RATE = 0.1;
    private static final int EPOCHS = 2000;
    private static final double L2 = 0.001;
    private static final int FOLDS = 5;
    private static final Path OUT_DIR = Path.of("outputs");

    public static void main(String[] args) throws Exception {
        System.out.println("Garbha Analytics: IVF Outcome Prediction");

        List<Case> all;
        if (args.length == 0) {
            System.out.println("Data: SYNTHETIC (demo only, not for clinical use)");
            all = new ArrayList<>(SyntheticData.generate(2000, SEED));
            ReportWriter.writeCases(all, OUT_DIR.resolve("synthetic_cycles.csv"));
        } else {
            CsvLoader.Result loaded = CsvLoader.load(Path.of(args[0]));
            System.out.printf("Data: %s (%d valid rows, %d skipped)%n",
                    args[0], loaded.cases().size(), loaded.skipped());
            loaded.warnings().forEach(w -> System.out.println("  warning: " + w));
            all = new ArrayList<>(loaded.cases());
        }
        System.out.println();

        DataSummary.print(all);

        Collections.shuffle(all, new Random(SEED));
        int cut = (int) (all.size() * 0.8);
        List<Case> train = new ArrayList<>(all.subList(0, cut));
        List<Case> test = new ArrayList<>(all.subList(cut, all.size()));

        IvfOutcomeModel model = new IvfOutcomeModel(LEARNING_RATE, EPOCHS, L2);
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
        double auc = Evaluation.auc(model, test);
        System.out.printf("Held-out test (%d cases, threshold 0.5):%n", test.size());
        System.out.printf("  Accuracy:  %.1f%%%n", 100.0 * c.accuracy());
        System.out.printf("  Precision: %.1f%%%n", 100.0 * c.precision());
        System.out.printf("  Recall:    %.1f%%%n", 100.0 * c.recall());
        System.out.printf("  ROC AUC:   %.3f (0.5 is chance, 1.0 is perfect)%n", auc);
        System.out.printf("  Confusion: TP=%d TN=%d FP=%d FN=%d%n%n", c.tp(), c.tn(), c.fp(), c.fn());

        double[] folds = Evaluation.kFoldAuc(all, FOLDS, SEED, LEARNING_RATE, EPOCHS, L2);
        double mean = Arrays.stream(folds).average().orElse(0.5);
        double var = 0.0;
        for (double f : folds) var += (f - mean) * (f - mean);
        System.out.printf("%d-fold cross-validation ROC AUC: mean %.3f, sd %.3f%n%n",
                FOLDS, mean, Math.sqrt(var / folds.length));

        System.out.println("Example predictions (illustrative inputs, not patients):");
        List<Patient> examples = List.of(
                new Patient(29.5, 3.2, 1, 4, 10.5),
                new Patient(33.0, 2.1, 1, 3, 9.0),
                new Patient(38.0, 0.9, 2, 2, 7.0));
        for (Patient p : examples) {
            double prob = model.predict(p);
            System.out.printf("  Age %.1f, AMH %.1f, grade %d, endometrium %.1f mm -> %.1f%% (%s)%n",
                    p.age(), p.amh(), p.embryoGrade(), p.endometriumMm(), 100.0 * prob, band(prob));
        }
        System.out.println();

        ReportWriter.writePredictions(model, test, OUT_DIR.resolve("predictions.csv"));
        ReportWriter.writeMetrics(OUT_DIR.resolve("metrics.csv"), c, auc, folds);
        System.out.println("Reports written to " + OUT_DIR.toAbsolutePath());
        System.out.println("Predictions estimate likelihood from past patterns. They do not replace clinical judgment.");
    }

    private static String band(double p) {
        if (p >= 0.6) return "higher predicted chance";
        if (p >= 0.4) return "moderate predicted chance";
        return "lower predicted chance";
    }
}