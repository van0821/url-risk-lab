from pathlib import Path
from joblib import load

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = (
    PROJECT_ROOT
    / "models"
    / "day06"
    / "random_forest.joblib"
)
MODEL_VERSION = "day06-random-forest-v1"
EXPECTED_FEATURE_COUNT = 30

def load_model():
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"模型文件不存在:{MODEL_PATH}"
        )

    model = load(MODEL_PATH)

    if model.n_features_in_ != EXPECTED_FEATURE_COUNT:
        raise RuntimeError(
            "模型特征数量不符合要求："
            f"期望{EXPECTED_FEATURE_COUNT}"
            f"实际{model.n_features_in_}"
        )

    return model
