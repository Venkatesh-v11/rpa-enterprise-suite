# Garbha Analytics: IVF Outcome Prediction (Java)

A pure-Java logistic regression pipeline that estimates the likelihood of a successful IVF outcome from clinical features. It uses only the Java standard library.

**Demo notice:** The included data is synthetic and generated for testing. These results are not clinical findings and must not be used for medical decisions.

## What it does
- Standardizes features using training data only (no leakage into the test set)
- Trains logistic regression with batch gradient descent and L2 regularization
- Evaluates with accuracy, precision, recall, confusion matrix, and ROC AUC
- Explains each feature's direction of influence

## Project layout
```
GarbhaAnalytics/
  src/garbha/Patient.java          input features and validation
  src/garbha/Case.java             a cycle with its known outcome
  src/garbha/IvfOutcomeModel.java  training and prediction
  src/garbha/Evaluation.java       metrics
  src/garbha/SyntheticData.java    demo data generator
  src/garbha/Main.java             end-to-end run
```

## Run
Requires Java 17 or newer (a JDK, so `javac` is available).

```
javac -d out src/garbha/*.java
java -cp out garbha.Main
```

## Using real data
Replace `SyntheticData` with a loader for your dataset (for example, a CSV reader that builds `Case` objects). Update `Patient` and `FEATURE_NAMES` to match your columns, and keep the train/test split before fitting the model.