import pandas as pd

path = r"..\data\interim\day04\PhiUSIIL_url_label_provenance.csv"
df = pd.read_csv(path)

print("形状：", df.shape)
print("列名：", df.columns)
print("前五行：")
print(df.head(5))
print("标签统计：")
print(df["label"].value_counts())

print("缺失 URL", df["url_raw"].isna().sum())
print("不同 URL", df["url_raw"].nunique())
print("多出来的重复行：", df.duplicated(subset=["url_raw"]).sum())
print("涉及重复组的全部行", df.duplicated(subset=["url_raw"], keep=False).sum())
