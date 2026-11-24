import pandas as pd

from scripts.day06_features import extract_features


THRESHOLD = 0.1


def predict_url(model, canonical_url):
    features = extract_features(canonical_url)
    features_table = (
        pd.DataFrame([features])
        [model.feature_names_in_]
    )

    probability = model.predict_proba(features_table)[0, 1]
    probability = round(float(probability), 6)

    label_result = (
        "phishing"
        if probability >= THRESHOLD
        else "normal"
    )

    return probability, label_result
