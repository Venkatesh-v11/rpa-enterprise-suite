package garbha;

/** One historical cycle with its known outcome. */
public record Case(Patient patient, boolean successful) {
}