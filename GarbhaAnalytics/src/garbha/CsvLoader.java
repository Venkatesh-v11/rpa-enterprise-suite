package garbha;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * Loads cycles from a CSV file with the header:
 * age,amh,embryos_transferred,embryo_grade,endometrium_mm,successful
 * Invalid rows are skipped and reported, not silently dropped.
 */
public final class CsvLoader {

    private static final List<String> REQUIRED = List.of(
            "age", "amh", "embryos_transferred", "embryo_grade", "endometrium_mm", "successful");

    public record Result(List<Case> cases, int skipped, List<String> warnings) {
    }

    private CsvLoader() {
    }

    public static Result load(Path file) throws IOException {
        List<String> lines = Files.readAllLines(file);
        if (lines.isEmpty()) throw new IOException("File is empty: " + file);

        String[] header = lines.get(0).split(",", -1);
        Map<String, Integer> col = new HashMap<>();
        for (int i = 0; i < header.length; i++) {
            col.put(header[i].trim().toLowerCase(Locale.ROOT), i);
        }
        for (String name : REQUIRED) {
            if (!col.containsKey(name)) throw new IOException("Missing column '" + name + "' in " + file);
        }

        List<Case> cases = new ArrayList<>();
        List<String> warnings = new ArrayList<>();
        int skipped = 0;
        for (int ln = 1; ln < lines.size(); ln++) {
            String line = lines.get(ln).trim();
            if (line.isEmpty()) continue;
            try {
                String[] f = line.split(",", -1);
                Patient p = new Patient(
                        Double.parseDouble(get(f, col, "age")),
                        Double.parseDouble(get(f, col, "amh")),
                        Integer.parseInt(get(f, col, "embryos_transferred")),
                        Integer.parseInt(get(f, col, "embryo_grade")),
                        Double.parseDouble(get(f, col, "endometrium_mm")));
                cases.add(new Case(p, parseOutcome(get(f, col, "successful"))));
            } catch (IllegalArgumentException e) {
                skipped++;
                if (warnings.size() < 10) warnings.add("line " + (ln + 1) + ": " + e.getMessage());
            }
        }
        if (cases.isEmpty()) throw new IOException("No valid rows in " + file);
        return new Result(cases, skipped, warnings);
    }

    private static String get(String[] f, Map<String, Integer> col, String name) {
        int i = col.get(name);
        if (i >= f.length) throw new IllegalArgumentException("row has too few columns");
        return f[i].trim();
    }

    private static boolean parseOutcome(String s) {
        return switch (s.toLowerCase(Locale.ROOT)) {
            case "1", "yes", "true", "success" -> true;
            case "0", "no", "false", "failure" -> false;
            default -> throw new IllegalArgumentException("unrecognized outcome '" + s + "'");
        };
    }
}