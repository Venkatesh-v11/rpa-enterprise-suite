package garbha;

import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;

/** Writes CSV files that Power BI or Excel can open. Uses Locale.ROOT so decimals are always dots. */
public final class ReportWriter {

    private ReportWriter() {
    }

    public static void writeCases(List<Case> data, Path file) throws IOException {
        Files.createDirectories(file.getParent());
        try (BufferedWriter w = Files.newBufferedWriter(file)) {
            w.write("age,amh,embryos_transferred,embryo_grade,endometrium_mm,successful");
            w.newLine();
            for (Case c : data) {
                Patient p = c.patient();
                w.write(String.format(Locale.ROOT, "%.1f,%.1f,%d,%d,%.1f,%d",
                        p.age(), p.amh(), p.embryosTransferred(), p.embryoGrade(), p.endometriumMm(),
                        c.successful() ? 1 : 0));
                w.newLine();
            }
        }
    }

    public static void writePredictions(IvfOutcomeModel model, List<Case> data, Path file) throws IOException {
        Files.createDirectories(file.getParent());
        try (BufferedWriter w = Files.newBufferedWriter(file)) {
            w.write("age,amh,embryos_transferred,embryo_grade,endometrium_mm,actual_success,predicted_probability,predicted_success");
            w.newLine();
            for (Case c : data) {
                Patient p = c.patient();
                double prob = model.predict(p);
                w.write(String.format(Locale.ROOT, "%.1f,%.1f,%d,%d,%.1f,%d,%.4f,%d",
                        p.age(), p.amh(), p.embryosTransferred(), p.embryoGrade(), p.endometriumMm(),
                        c.successful() ? 1 : 0, prob, prob >= 0.5 ? 1 : 0));
                w.newLine();
            }
        }
    }

    public static void writeMetrics(Path file, Evaluation.Confusion c, double auc, double[] foldAuc) throws IOException {
        Files.createDirectories(file.getParent());
        StringBuilder sb = new StringBuilder("metric,value\n");
        sb.append(String.format(Locale.ROOT, "accuracy,%.4f\n", c.accuracy()));
        sb.append(String.format(Locale.ROOT, "precision,%.4f\n", c.precision()));
        sb.append(String.format(Locale.ROOT, "recall,%.4f\n", c.recall()));
        sb.append(String.format(Locale.ROOT, "roc_auc,%.4f\n", auc));
        sb.append("tp,").append(c.tp()).append('\n');
        sb.append("tn,").append(c.tn()).append('\n');
        sb.append("fp,").append(c.fp()).append('\n');
        sb.append("fn,").append(c.fn()).append('\n');
        for (int i = 0; i < foldAuc.length; i++) {
            sb.append(String.format(Locale.ROOT, "cv_fold_%d_auc,%.4f%n", i + 1, foldAuc[i]));
        }
        Files.writeString(file, sb.toString());
    }
}