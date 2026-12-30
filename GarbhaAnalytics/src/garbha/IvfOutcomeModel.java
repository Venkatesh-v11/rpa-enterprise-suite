package garbha;

import java.util.List;

/**
 * Logistic regression trained with batch gradient descent.
 * Features are standardized (mean 0, standard deviation 1) using training data only.
 */
public final class IvfOutcomeModel {

    private final double learningRate;
    private final int epochs;
    private final double l2;

    private double[] means;
    private double[] stds;
    private double[] weights;
    private double bias;

    public IvfOutcomeModel(double learningRate, int epochs, double l2) {
        this.learningRate = learningRate;
        this.epochs = epochs;
        this.l2 = l2;
    }

    public void train(List<Case> data) {
        if (data.isEmpty()) throw new IllegalArgumentException("No training data");
        int n = data.size();
        int d = Patient.FEATURE_COUNT;

        means = new double[d];
        stds = new double[d];
        for (Case c : data) {
            double[] x = c.patient().features();
            for (int j = 0; j < d; j++) means[j] += x[j];
        }
        for (int j = 0; j < d; j++) means[j] /= n;

        for (Case c : data) {
            double[] x = c.patient().features();
            for (int j = 0; j < d; j++) stds[j] += Math.pow(x[j] - means[j], 2);
        }
        for (int j = 0; j < d; j++) {
            stds[j] = Math.sqrt(stds[j] / n);
            if (stds[j] < 1e-9) stds[j] = 1.0;
        }

        double[][] x = new double[n][];
        double[] y = new double[n];
        for (int i = 0; i < n; i++) {
            x[i] = scale(data.get(i).patient().features());
            y[i] = data.get(i).successful() ? 1.0 : 0.0;
        }

        weights = new double[d];
        bias = 0.0;
        for (int e = 0; e < epochs; e++) {
            double[] gradW = new double[d];
            double gradB = 0.0;
            for (int i = 0; i < n; i++) {
                double error = sigmoid(dot(weights, x[i]) + bias) - y[i];
                for (int j = 0; j < d; j++) gradW[j] += error * x[i][j];
                gradB += error;
            }
            for (int j = 0; j < d; j++) {
                weights[j] -= learningRate * (gradW[j] / n + l2 * weights[j]);
            }
            bias -= learningRate * gradB / n;
        }
    }

    /** Probability of a successful outcome, between 0 and 1. */
    public double predict(Patient patient) {
        requireTrained();
        return sigmoid(dot(weights, scale(patient.features())) + bias);
    }

    /** Weights in standardized units. Positive means the feature raises predicted success. */
    public double[] standardizedWeights() {
        requireTrained();
        return weights.clone();
    }

    private double[] scale(double[] raw) {
        double[] out = new double[raw.length];
        for (int j = 0; j < raw.length; j++) out[j] = (raw[j] - means[j]) / stds[j];
        return out;
    }

    private void requireTrained() {
        if (weights == null) throw new IllegalStateException("Train the model before predicting");
    }

    private static double sigmoid(double z) {
        return 1.0 / (1.0 + Math.exp(-z));
    }

    private static double dot(double[] a, double[] b) {
        double sum = 0.0;
        for (int i = 0; i < a.length; i++) sum += a[i] * b[i];
        return sum;
    }
}