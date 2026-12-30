package garbha;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;

public final class GarbhaTests {

    private static int passed = 0;
    private static int failed = 0;

    private interface Action {
        void run();
    }

    private static void check(String name, boolean ok) {
        if (ok) {
            passed++;
            System.out.println("[PASS] " + name);
        } else {
            failed++;
            System.out.println("[FAIL] " + name);
        }
    }

    private static boolean throwsIllegalArgument(Action a) {
        try {
            a.run();
            return false;
        } catch (IllegalArgumentException e) {
            return true;
        }
    }

    public static void main(String[] args) throws IOException {
        check("Patient rejects age under 18", throwsIllegalArgument(() -> new Patient(15, 2, 1, 3, 9)));
        check("Patient rejects grade above 5", throwsIllegalArgument(() -> new Patient(30, 2, 1, 6, 9)));
        check("Patient rejects negative AMH", throwsIllegalArgument(() -> new Patient(30, -1, 1, 3, 9)));
        check("Patient accepts a valid record", !throwsIllegalArgument(() -> new Patient(30, 2, 1, 3, 9)));

        List<Case> data = new ArrayList<>(SyntheticData.generate(1500, 7L));
        Collections.shuffle(data, new Random(7L));
        List<Case> train = new ArrayList<>(data.subList(0, 1200));
        List<Case> test = new ArrayList<>(data.subList(1200, 1500));

        IvfOutcomeModel model = new IvfOutcomeModel(0.1, 2000, 0.001);
        model.train(train);
        double[] w = model.standardizedWeights();
        check("Grade gets a positive weight (matches synthetic signal)", w[3] > 0);
        check("Age gets a negative weight (matches synthetic signal)", w[0] < 0);
        check("Held-out AUC is above 0.6", Evaluation.auc(model, test) > 0.6);

        double p = model.predict(new Patient(30, 2.5, 1, 3, 9));
        check("Prediction is a probability between 0 and 1", p > 0 && p < 1);

        Evaluation.Confusion c = Evaluation.confusion(model, test, 0.5);
        check("Confusion matrix covers every test case", c.total() == test.size());

        List<Case> separable = new ArrayList<>();
        Random r = new Random(1);
        for (int i = 0; i < 400; i++) {
            double age = 20 + r.nextDouble() * 25;
            separable.add(new Case(new Patient(age, 2, 1, 3, 9), age < 35));
        }
        IvfOutcomeModel sepModel = new IvfOutcomeModel(0.1, 2000, 0.001);
        sepModel.train(separable);
        check("Perfectly separable data gives AUC above 0.98", Evaluation.auc(sepModel, separable) > 0.98);

        List<Case> oneClass = List.of(
                new Case(new Patient(30, 2, 1, 3, 9), true),
                new Case(new Patient(31, 2, 1, 3, 9), true));
        check("AUC is 0.5 when only one outcome class exists", Evaluation.auc(model, oneClass) == 0.5);

        double[] folds = Evaluation.kFoldAuc(data, 5, 7L, 0.1, 500, 0.001);
        check("Cross-validation returns one AUC per fold", folds.length == 5);

        Path good = Files.createTempFile("garbha", ".csv");
        Files.writeString(good, String.join("\n",
                "age,amh,embryos_transferred,embryo_grade,endometrium_mm,successful",
                "30,2.5,1,3,9.0,1",
                "40,0.8,2,2,7.5,no",
                "99,2.0,1,3,9.0,1",
                "35,1.0,1,4,8.0,maybe") + "\n");
        CsvLoader.Result res = CsvLoader.load(good);
        check("CSV loader keeps valid rows", res.cases().size() == 2);
        check("CSV loader counts invalid rows as skipped", res.skipped() == 2);
        Files.deleteIfExists(good);

        Path bad = Files.createTempFile("garbha", ".csv");
        Files.writeString(bad, "age,amh\n30,2\n");
        boolean rejected = false;
        try {
            CsvLoader.load(bad);
        } catch (IOException e) {
            rejected = true;
        }
        check("CSV loader rejects a file with missing columns", rejected);
        Files.deleteIfExists(bad);

        System.out.printf("%n%d passed, %d failed%n", passed, failed);
        if (failed > 0) System.exit(1);
    }
}