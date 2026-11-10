import argparse
from pathlib import Path

import pandas as pd
from joblib import load

from app.url_utils import normalize_url
from scripts.day06_features import extract_features


MODEL_PATH = (
    Path(__file__)
    .resolve()
    .parent.parent
    / "models"
    / "day06"
    / "random_forest.joblib"
)

THRESHOLD = 0.1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    args = parser.parse_args()

    try:
        canonical = normalize_url(args.url)
    except ValueError as error:
        print(f"输入错误：{error}")
        raise SystemExit(1)

    model = load(MODEL_PATH)
    assert model.n_features_in_ == 30

    features = extract_features(canonical)
    features_table = (
        pd.DataFrame([features])
        [model.feature_names_in_]
    )

    probability = model.predict_proba(features_table)[0, 1]

    label = (
        "疑似钓鱼"
        if probability >= THRESHOLD
        else "正常"
    )

    importance_pairs = zip(
        model.feature_names_in_,
        model.feature_importances_,
    )

    top_features = sorted(
        importance_pairs,
        key=lambda pair: pair[1],
        reverse=True,
    )

    for feature, importance in top_features[:5]:
        current_value = features[feature]
        print(
            f"{feature}:"
            f"当前值={current_value}, "
            f"模型总体重要性={importance:.2%}"
        )

    print(f"钓鱼概率：{probability:.4f}")
    print(f"预测标签：{label}")


if __name__ == "__main__":
    main()
