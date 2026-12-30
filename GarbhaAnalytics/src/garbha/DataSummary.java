package garbha;

import java.util.List;
import java.util.Locale;
import java.util.function.Predicate;

/** Exploratory summary: feature ranges and success rates by group. */
public final class DataSummary {

    private DataSummary() {
    }

    public static void print(List<Case> data) {
        int n = data.size();
        System.out.printf("Feature summary (n=%d)%n", n);
        System.out.printf("  %-22s %8s %8s %8s %8s%n", "Feature", "min", "mean", "max", "std");
        for (int j = 0; j < Patient.FEATURE_COUNT; j++) {
            double min = Double.MAX_VALUE, max = -Double.MAX_VALUE, sum = 0.0;
            for (Case c : data) {
                double v = c.patient().features()[j];
                min = Math.min(min, v);
                max = Math.max(max, v);
                sum += v;
            }
            double mean = sum / n, var = 0.0;
            for (Case c : data) {
                double d = c.patient().features()[j] - mean;
                var += d * d;
            }
            System.out.printf(Locale.ROOT, "  %-22s %8.2f %8.2f %8.2f %8.2f%n",
                    Patient.FEATURE_NAMES[j], min, mean, max, Math.sqrt(var / n));
        }
        System.out.println();

        System.out.println("Success rate by embryo grade:");
        for (int g = 1; g <= 5; g++) {
            final int grade = g;
            rate("  grade " + g, data, c -> c.patient().embryoGrade() == grade);
        }
        System.out.println("Success rate by age group:");
        rate("  under 35", data, c -> c.patient().age() < 35);
        rate("  35 to 39", data, c -> c.patient().age() >= 35 && c.patient().age() < 40);
        rate("  40 and over", data, c -> c.patient().age() >= 40);
        System.out.println();
    }

    private static void rate(String label, List<Case> data, Predicate<Case> inGroup) {
        int total = 0, wins = 0;
        for (Case c : data) {
            if (inGroup.test(c)) {
                total++;
                if (c.successful()) wins++;
            }
        }
        if (total == 0) System.out.printf("%s: no cases%n", label);
        else System.out.printf(Locale.ROOT, "%s: %.1f%% of %d cycles%n", label, 100.0 * wins / total, total);
    }
}