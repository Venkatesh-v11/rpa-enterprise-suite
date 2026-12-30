# Garbha Analytics: IVF Outcome Prediction (Java)

A pure-Java logistic regression pipeline that estimates the likelihood of a successful IVF outcome from clinical features. It uses only the Java standard library.

**Demo notice:** The default run uses synthetic data. Its results are not clinical findings and must not be used for medical decisions.

## Features
- Loads cycles from a CSV file or generates synthetic demo data
- Validates each row and reports skipped rows
- Summarizes features and success rates by embryo grade and age group
- Standardizes features using training data only
- Trains logistic regression with gradient descent and L2 regularization
- Evaluates with a held-out test set (accuracy, precision, recall, confusion matrix, ROC AUC) and 5-fold cross-validation
- Writes CSV reports for Power BI or Excel

## Build and test
Requires Java 17 or newer.

    javac -d out src/garbha/*.java test/garbha/*.java
    java -cp out garbha.GarbhaTests

## Run
    java -cp out garbha.Main                    (synthetic data)
    java -cp out garbha.Main path\to\cycles.csv (your own data)

CSV header (case-insensitive):
age,amh,embryos_transferred,embryo_grade,endometrium_mm,successful

`successful` accepts 1/0, yes/no, true/false, or success/failure. Remove patient identifiers before using real data, and only use data you are allowed to use.