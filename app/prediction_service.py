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

def build_key_features(model, canonical_url, limit=5):
    features = extract_features(canonical_url)

    importance_pairs = zip(
        model.feature_names_in_,
        model.feature_importances_,
    )

    ranked_features = sorted(
        importance_pairs,
        key=lambda pair: pair[1],
        reverse=True,
    )

    result = []

    for feature_name, importance in ranked_features[:limit]:
        result.append(
            {
                "feature": feature_name,
                "value": features[feature_name],
                "importance": round(float(importance), 6),
            }
        )

    return result
