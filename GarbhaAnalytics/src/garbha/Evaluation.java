package garbha;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;

/** Accuracy, precision, recall, ROC AUC, and k-fold cross-validation. */
public final class Evaluation {

    private Evaluation() {
    }

    public record Confusion(int tp, int tn, int fp, int fn) {
        public int total() { return tp + tn + fp + fn; }
        public double accuracy() { return ratio(tp + tn, total()); }
        public double precision() { return ratio(tp, tp + fp); }
        public double recall() { return ratio(tp, tp + fn); }

        private static double ratio(int a, int b) {
            return b == 0 ? 0.0 : (double) a / b;
        }
    }

    public static Confusion confusion(IvfOutcomeModel model, List<Case> data, double threshold) {
        int tp = 0, tn = 0, fp = 0, fn = 0;
        for (Case c : data) {
            boolean predicted = model.predict(c.patient()) >= threshold;
            if (predicted && c.successful()) tp++;
            else if (predicted) fp++;
            else if (c.successful()) fn++;
            else tn++;
        }
        return new Confusion(tp, tn, fp, fn);
    }

    /** Probability that a random success is ranked above a random failure. 0.5 means chance. */
    public static double auc(IvfOutcomeModel model, List<Case> data) {
        List<Double> positives = new ArrayList<>();
        List<Double> negatives = new ArrayList<>();
        for (Case c : data) {
            double p = model.predict(c.patient());
            (c.successful() ? positives : negatives).add(p);
        }
        if (positives.isEmpty() || negatives.isEmpty()) return 0.5;

        double wins = 0.0;
        for (double pos : positives) {
            for (double neg : negatives) {
                if (pos > neg) wins += 1.0;
                else if (pos == neg) wins += 0.5;
            }
        }
        return wins / ((double) positives.size() * negatives.size());
    }

    /** Test-fold ROC AUC for each of k folds. Each case is tested exactly once. */
    public static double[] kFoldAuc(List<Case> data, int k, long seed, double lr, int epochs, double l2) {
        if (k < 2 || k > data.size()) throw new IllegalArgumentException("k must be between 2 and the number of cases");
        List<Case> shuffled = new ArrayList<>(data);
        Collections.shuffle(shuffled, new Random(seed));
        double[] out = new double[k];
        for (int f = 0; f < k; f++) {
            List<Case> train = new ArrayList<>();
            List<Case> test = new ArrayList<>();
            for (int i = 0; i < shuffled.size(); i++) {
                if (i % k == f) test.add(shuffled.get(i));
                else train.add(shuffled.get(i));
            }
            IvfOutcomeModel model = new IvfOutcomeModel(lr, epochs, l2);
            model.train(train);
            out[f] = auc(model, test);
        }
        return out;
    }
}