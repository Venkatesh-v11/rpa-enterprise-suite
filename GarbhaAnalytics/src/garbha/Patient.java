package garbha;

/**
 * Clinical input features for one IVF cycle.
 * Replace or extend these fields to match your real dataset.
 */
public record Patient(double age, double amh, int embryosTransferred, int embryoGrade, double endometriumMm) {

    public static final int FEATURE_COUNT = 5;
    public static final String[] FEATURE_NAMES = {
        "Age (years)", "AMH (ng/mL)", "Embryos transferred", "Embryo grade (1-5)", "Endometrium (mm)"
    };

    public Patient {
        if (age < 18 || age > 55) throw new IllegalArgumentException("Age must be 18 to 55: " + age);
        if (amh < 0) throw new IllegalArgumentException("AMH cannot be negative: " + amh);
        if (embryosTransferred < 0 || embryosTransferred > 5) throw new IllegalArgumentException("Embryos transferred must be 0 to 5");
        if (embryoGrade < 1 || embryoGrade > 5) throw new IllegalArgumentException("Embryo grade must be 1 to 5");
        if (endometriumMm <= 0) throw new IllegalArgumentException("Endometrium thickness must be positive");
    }

    public double[] features() {
        return new double[] {age, amh, embryosTransferred, embryoGrade, endometriumMm};
    }
}