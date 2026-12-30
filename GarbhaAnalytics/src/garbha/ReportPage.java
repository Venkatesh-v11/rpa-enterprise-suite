package garbha;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/** Builds outputs/report.html from metrics.csv and predictions.csv written by Main. */
public final class ReportPage {

    private ReportPage() {
    }

    public static void main(String[] args) throws IOException {
        Path dir = Path.of("outputs");
        Map<String, Double> m = readMetrics(dir.resolve("metrics.csv"));
        List<String[]> rows = readRows(dir.resolve("predictions.csv"));

        int[] hitsPos = new int[10];
        int[] hitsNeg = new int[10];
        int[] gradeN = new int[6];
        int[] gradeWins = new int[6];
        double[] gradeProb = new double[6];
        for (String[] r : rows) {
            int grade = Integer.parseInt(r[3]);
            boolean win = r[5].equals("1");
            double p = Double.parseDouble(r[6]);
            int bin = Math.min(9, (int) (p * 10));
            if (win) hitsPos[bin]++;
            else hitsNeg[bin]++;
            gradeN[grade]++;
            if (win) gradeWins[grade]++;
            gradeProb[grade] += p;
        }

        List<Double> folds = new ArrayList<>();
        for (int i = 1; m.containsKey("cv_fold_" + i + "_auc"); i++) {
            folds.add(m.get("cv_fold_" + i + "_auc"));
        }

        StringBuilder h = new StringBuilder();
        h.append("<!DOCTYPE html><html lang='en'><head><meta charset='UTF-8'>");
        h.append("<meta name='viewport' content='width=device-width, initial-scale=1.0'>");
        h.append("<title>Garbha Analytics Report</title><style>");
        h.append("body{margin:0;background:#070b16;color:#e8ecf4;font-family:system-ui,'Segoe UI',Roboto,sans-serif;line-height:1.5}");
        h.append(".wrap{max-width:1000px;margin:0 auto;padding:40px 24px}");
        h.append("h1{margin:0 0 4px;background:linear-gradient(90deg,#38bdf8,#a78bfa);-webkit-background-clip:text;background-clip:text;color:transparent;font-size:2.2rem}");
        h.append(".sub{color:#8f9bb3;margin-bottom:22px}");
        h.append(".banner{background:rgba(251,191,36,.1);border:1px solid rgba(251,191,36,.4);color:#fbbf24;padding:12px 16px;border-radius:12px;margin-bottom:24px;font-size:14px}");
        h.append(".kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin-bottom:24px}");
        h.append(".kpi{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.1);border-radius:16px;padding:18px}");
        h.append(".kpi .v{font-size:1.9rem;font-weight:800;color:#38bdf8}.kpi .l{color:#8f9bb3;font-size:12px;letter-spacing:.12em;text-transform:uppercase}");
        h.append(".card{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.1);border-radius:16px;padding:20px;margin-bottom:20px}");
        h.append(".card h2{margin:0 0 4px;font-size:1.2rem}.card p{color:#8f9bb3;margin:0 0 12px;font-size:14px}");
        h.append("table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:8px 10px;border-bottom:1px solid rgba(255,255,255,.08);text-align:left}");
        h.append("th{color:#8f9bb3;font-weight:600}.legend span{display:inline-block;margin-right:14px;font-size:13px;color:#8f9bb3}");
        h.append(".dot{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:6px;vertical-align:middle}");
        h.append(".foot{color:#64748b;font-size:12px;margin-top:28px}");
        h.append("</style></head><body><div class='wrap'>");

        h.append("<h1>Garbha Analytics: IVF Outcome Prediction</h1>");
        h.append("<div class='sub'>Model report generated from metrics.csv and predictions.csv</div>");
        h.append("<div class='banner'>Demo report. Results describe how the model behaves on this data. They are not clinical evidence and must not guide medical decisions.</div>");

        h.append("<div class='kpis'>");
        kpi(h, pct(m.get("accuracy")), "Accuracy");
        kpi(h, pct(m.get("precision")), "Precision");
        kpi(h, pct(m.get("recall")), "Recall");
        kpi(h, String.format(Locale.ROOT, "%.3f", m.get("roc_auc")), "ROC AUC");
        h.append("</div>");

        h.append("<div class='card'><h2>Confusion matrix (held-out test set)</h2>");
        h.append("<p>Threshold 0.5. Correct predictions are on the diagonal.</p>");
        h.append("<table><tr><th></th><th>Predicted success</th><th>Predicted failure</th></tr>");
        h.append(String.format(Locale.ROOT,
                "<tr><th>Actual success</th><td>%d (true positive)</td><td>%d (false negative)</td></tr>",
                m.get("tp").intValue(), m.get("fn").intValue()));
        h.append(String.format(Locale.ROOT,
                "<tr><th>Actual failure</th><td>%d (false positive)</td><td>%d (true negative)</td></tr>",
                m.get("fp").intValue(), m.get("tn").intValue()));
        h.append("</table></div>");

        h.append("<div class='card'><h2>Predicted probability by actual outcome</h2>");
        h.append("<p>A good model pushes green bars toward 1 and red bars toward 0.</p>");
        h.append("<div class='legend'><span><i class='dot' style='background:#34d399'></i>Actual success</span>");
        h.append("<span><i class='dot' style='background:#f87171'></i>Actual failure</span></div>");
        h.append(histogram(hitsPos, hitsNeg));
        h.append("</div>");

        h.append("<div class='card'><h2>Cross-validation ROC AUC by fold</h2>");
        h.append("<p>Each fold is tested once. Stable bars mean the result does not depend on one split.</p>");
        h.append(foldBars(folds));
        h.append("</div>");

        h.append("<div class='card'><h2>Outcomes by embryo grade</h2>");
        h.append("<p>Actual success rate versus the average predicted probability, in the test set.</p>");
        h.append("<table><tr><th>Grade</th><th>Cycles</th><th>Actual success</th><th>Avg predicted</th></tr>");
        for (int g = 1; g <= 5; g++) {
            if (gradeN[g] == 0) {
                h.append(String.format(Locale.ROOT, "<tr><td>%d</td><td>0</td><td>no cases</td><td>-</td></tr>", g));
            } else {
                h.append(String.format(Locale.ROOT,
                        "<tr><td>%d</td><td>%d</td><td>%.1f%%</td><td>%.1f%%</td></tr>",
                        g, gradeN[g], 100.0 * gradeWins[g] / gradeN[g], 100.0 * gradeProb[g] / gradeN[g]));
            }
        }
        h.append("</table></div>");

        h.append("<div class='foot'>Generated by garbha.ReportPage. Source: outputs/metrics.csv and outputs/predictions.csv.</div>");
        h.append("</div></body></html>");

        Path out = dir.resolve("report.html");
        Files.writeString(out, h.toString());
        System.out.println("[OK] Report written: " + out.toAbsolutePath());
    }

    private static void kpi(StringBuilder h, String value, String label) {
        h.append("<div class='kpi'><div class='v'>").append(value)
                .append("</div><div class='l'>").append(label).append("</div></div>");
    }

    private static String pct(double v) {
        return String.format(Locale.ROOT, "%.1f%%", 100.0 * v);
    }

    private static String histogram(int[] pos, int[] neg) {
        int max = 1;
        for (int i = 0; i < 10; i++) max = Math.max(max, Math.max(pos[i], neg[i]));
        int w = 640, hgt = 240, pad = 30;
        double bw = (w - 2.0 * pad) / 10.0;
        double plot = hgt - 2.0 * pad;
        StringBuilder s = new StringBuilder();
        s.append(String.format(Locale.ROOT, "<svg viewBox='0 0 %d %d' width='100%%'>", w, hgt));
        for (int i = 0; i < 10; i++) {
            double x = pad + i * bw;
            double hp = plot * pos[i] / max;
            double hn = plot * neg[i] / max;
            s.append(String.format(Locale.ROOT,
                    "<rect x='%.1f' y='%.1f' width='%.1f' height='%.1f' rx='2' fill='#34d399'/>",
                    x + 2, hgt - pad - hp, bw / 2 - 3, hp));
            s.append(String.format(Locale.ROOT,
                    "<rect x='%.1f' y='%.1f' width='%.1f' height='%.1f' rx='2' fill='#f87171'/>",
                    x + bw / 2, hgt - pad - hn, bw / 2 - 3, hn));
            s.append(String.format(Locale.ROOT,
                    "<text x='%.1f' y='%d' font-size='11' fill='#8f9bb3'>%.1f</text>", x, hgt - 10, i / 10.0));
        }
        s.append("</svg>");
        return s.toString();
    }

    private static String foldBars(List<Double> folds) {
        if (folds.isEmpty()) return "<p>No cross-validation results found.</p>";
        int w = 640, hgt = 220, pad = 30;
        double slot = (w - 2.0 * pad) / folds.size();
        double plot = hgt - 2.0 * pad;
        StringBuilder s = new StringBuilder();
        s.append(String.format(Locale.ROOT, "<svg viewBox='0 0 %d %d' width='100%%'>", w, hgt));
        for (int i = 0; i < folds.size(); i++) {
            double v = Math.max(0, Math.min(1, folds.get(i)));
            double x = pad + i * slot;
            double bh = plot * v;
            s.append(String.format(Locale.ROOT,
                    "<rect x='%.1f' y='%.1f' width='%.1f' height='%.1f' rx='4' fill='#38bdf8'/>",
                    x + slot * 0.2, hgt - pad - bh, slot * 0.6, bh));
            s.append(String.format(Locale.ROOT,
                    "<text x='%.1f' y='%.1f' font-size='12' fill='#e8ecf4' text-anchor='middle'>%.3f</text>",
                    x + slot / 2, hgt - pad - bh - 6, folds.get(i)));
            s.append(String.format(Locale.ROOT,
                    "<text x='%.1f' y='%d' font-size='12' fill='#8f9bb3' text-anchor='middle'>Fold %d</text>",
                    x + slot / 2, hgt - 10, i + 1));
        }
        s.append("</svg>");
        return s.toString();
    }

    private static Map<String, Double> readMetrics(Path file) throws IOException {
        Map<String, Double> out = new HashMap<>();
        List<String> lines = Files.readAllLines(file);
        for (int i = 1; i < lines.size(); i++) {
            String line = lines.get(i).trim();
            if (line.isEmpty()) continue;
            String[] parts = line.split(",", 2);
            out.put(parts[0].trim(), Double.parseDouble(parts[1].trim()));
        }
        return out;
    }

    private static List<String[]> readRows(Path file) throws IOException {
        List<String[]> rows = new ArrayList<>();
        List<String> lines = Files.readAllLines(file);
        for (int i = 1; i < lines.size(); i++) {
            String line = lines.get(i).trim();
            if (!line.isEmpty()) rows.add(line.split(",", -1));
        }
        return rows;
    }
}