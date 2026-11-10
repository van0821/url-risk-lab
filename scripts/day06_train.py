import json
from pathlib import Path

import pandas as pd
from joblib import dump, load
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


DATA_PATH = Path(r"D:\sentilab\data\processed\day06\features.csv")
MODEL_PATH = Path(
    r"D:\sentilab\day1\models\day06\random_forest.joblib"
)
METRICS_PATH = Path(
    r"D:\sentilab\day1\reports\day06\metrics.json"
)

SELECTED_THRESHOLD = 0.1
FEATURE_EXCLUSIONS = {"url_canonical", "label", "split"}


def evaluate_split(y_true, probability, threshold):
    prediction = (probability >= threshold).astype(int)
    cm = confusion_matrix(y_true, prediction)
    tn, fp, fn, tp = cm.ravel()

    return {
        "confusion_matrix": cm.tolist(),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
        "precision": float(
            precision_score(
                y_true,
                prediction,
                zero_division=0,
            )
        ),
        "recall": float(
            recall_score(
                y_true,
                prediction,
                zero_division=0,
            )
        ),
        "f1": float(
            f1_score(
                y_true,
                prediction,
                zero_division=0,
            )
        ),
        "accuracy": float(
            accuracy_score(y_true, prediction)
        ),
        "pr_auc": float(
            average_precision_score(
                y_true,
                probability,
            )
        ),
        "false_positive_rate": float(
            fp / (fp + tn)
        ),
        "false_negative_rate": float(
            fn / (fn + tp)
        ),
    }


def compare_error_group(
    error_group,
    correct_group,
    feature_columns,
    top_n=8,
):
    error_means = error_group[feature_columns].mean()
    correct_means = correct_group[feature_columns].mean()
    differences = (
        error_means - correct_means
    ).sort_values(
        key=abs,
        ascending=False,
    )

    return [
        {
            "feature": str(feature),
            "error_mean": float(error_means[feature]),
            "correct_mean": float(correct_means[feature]),
            "difference": float(differences[feature]),
        }
        for feature in differences.head(top_n).index
    ]


def main():
    df = pd.read_csv(DATA_PATH)

    feature_columns = [
        column
        for column in df.columns
        if column not in FEATURE_EXCLUSIONS
    ]
    assert len(feature_columns) == 30

    train_df = df[df["split"] == "train"]
    validation_df = df[df["split"] == "validation"]
    test_df = df[df["split"] == "test"]

    X_train = train_df[feature_columns]
    y_train = train_df["label"]

    model = RandomForestClassifier(
        n_estimators=100,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    X_validation = validation_df[feature_columns]
    y_validation = validation_df["label"]
    validation_probability = model.predict_proba(
        X_validation
    )[:, 1]

    X_test = test_df[feature_columns]
    y_test = test_df["label"]
    test_probability = model.predict_proba(X_test)[:, 1]

    validation_metrics = evaluate_split(
        y_validation,
        validation_probability,
        SELECTED_THRESHOLD,
    )
    test_metrics = evaluate_split(
        y_test,
        test_probability,
        SELECTED_THRESHOLD,
    )

    test_analysis_df = X_test.copy()
    test_analysis_df["label"] = y_test.to_numpy()
    test_analysis_df["probability"] = test_probability
    test_analysis_df["prediction"] = (
        test_probability >= SELECTED_THRESHOLD
    ).astype(int)

    test_normal = test_analysis_df[
        test_analysis_df["label"] == 0
    ]
    test_phishing = test_analysis_df[
        test_analysis_df["label"] == 1
    ]
    false_positives = test_normal[
        test_normal["prediction"] == 1
    ]
    true_negatives = test_normal[
        test_normal["prediction"] == 0
    ]
    false_negatives = test_phishing[
        test_phishing["prediction"] == 0
    ]
    true_positives = test_phishing[
        test_phishing["prediction"] == 1
    ]

    error_analysis = {
        "scope": "test",
        "false_positive": {
            "count": int(len(false_positives)),
            "rate": float(
                len(false_positives) / len(test_normal)
            ),
            "mean_probability": float(
                false_positives["probability"].mean()
            ),
            "largest_mean_differences_vs_true_negative": (
                compare_error_group(
                    false_positives,
                    true_negatives,
                    feature_columns,
                )
            ),
        },
        "false_negative": {
            "count": int(len(false_negatives)),
            "rate": float(
                len(false_negatives) / len(test_phishing)
            ),
            "mean_probability": float(
                false_negatives["probability"].mean()
            ),
            "largest_mean_differences_vs_true_positive": (
                compare_error_group(
                    false_negatives,
                    true_positives,
                    feature_columns,
                )
            ),
        },
    }

    importance_df = pd.DataFrame(
        {
            "feature": feature_columns,
            "importance": model.feature_importances_,
        }
    ).sort_values(
        "importance",
        ascending=False,
    )

    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    dump(model, MODEL_PATH)

    loaded_model = load(MODEL_PATH)
    assert loaded_model.n_features_in_ == 30

    split_counts = {
        str(name): int(count)
        for name, count in df["split"].value_counts().items()
    }
    label_counts = {
        str(label): int(count)
        for label, count in (
            df["label"].value_counts().sort_index().items()
        )
    }

    metrics = {
        "schema_version": 1,
        "model_type": "RandomForestClassifier",
        "model_params": {
            "n_estimators": 100,
            "random_state": 42,
            "n_jobs": -1,
        },
        "model_path": str(MODEL_PATH),
        "data_path": str(DATA_PATH),
        "selected_threshold": SELECTED_THRESHOLD,
        "threshold_policy": (
            "Recall-priority threshold selected on validation; "
            "test was not used to tune the threshold."
        ),
        "dataset": {
            "rows": int(len(df)),
            "feature_count": len(feature_columns),
            "split_rows": split_counts,
            "label_counts": label_counts,
        },
        "feature_columns": feature_columns,
        "feature_importance": [
            {
                "feature": str(row.feature),
                "importance": float(row.importance),
            }
            for row in importance_df.itertuples(
                index=False
            )
        ],
        "validation": validation_metrics,
        "test": test_metrics,
        "error_analysis": error_analysis,
        "known_limitations": [
            (
                "The dataset has strong collection bias: all "
                "normal samples use HTTPS, while HTTP samples "
                "are all labeled phishing."
            ),
            (
                "Test metrics come from the same dataset "
                "distribution and may not generalize to real URLs."
            ),
            (
                "Feature importance describes model usage, "
                "not causal effects."
            ),
        ],
    }

    METRICS_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    with METRICS_PATH.open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            metrics,
            file,
            ensure_ascii=False,
            indent=2,
        )

    print("model saved:", MODEL_PATH)
    print("metrics saved:", METRICS_PATH)
    print("selected threshold:", SELECTED_THRESHOLD)
    print("validation metrics:", validation_metrics)
    print("test metrics:", test_metrics)
    print("error analysis:", error_analysis)
    print("top 10 feature importance:")
    print(
        importance_df.head(10).to_string(index=False)
    )


if __name__ == "__main__":
    main()
