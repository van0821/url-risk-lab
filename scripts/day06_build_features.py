from pathlib import Path

import pandas as pd

from day06_features import extract_features

data_path = Path(
    r"D:\sentilab\data\processed\day05\clean_urls.csv"
)

df = pd.read_csv(
    data_path,
    usecols=["url_canonical", "label", "split"],
)

feature_records = df["url_canonical"].map(extract_features)
feature_df = pd.DataFrame(
    feature_records.tolist(),
    index=df.index,
)

assert len(df) == 234687
assert df[["url_canonical", "label", "split"]].isna().sum().sum() == 0
assert set(df["split"].unique()) == {"train", "validation", "test"}
assert set(df["label"].unique()) == {0, 1}

full_df = pd.concat([df, feature_df], axis=1)
assert full_df.shape == (234687, 33)

output_dir = Path(r"D:\sentilab\data\processed\day06")
output_dir.mkdir(parents=True, exist_ok=True)
full_df.to_csv(output_dir / "features.csv", index=False)

print("full checks passed")
print("full shape:", full_df.shape)
print("feature missing:", feature_df.isna().sum().sum())
print("saved:", output_dir / "features.csv")
