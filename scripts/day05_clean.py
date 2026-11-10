from urllib.parse import urlsplit, urlunsplit
import pandas as pd
import tldextract
import hashlib
from pathlib import Path
import json
from datetime import datetime, timezone

extractor = tldextract.TLDExtract(suffix_list_urls=())

# 获取域名
def get_registrable_domain(url):
    host = urlsplit(url).hostname or ""
    result = extractor(host)
    return result.top_domain_under_public_suffix or host

# 规范化url
def normalize_url(raw_url):
    parts = urlsplit(raw_url)
    # 拆分后都小写
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()

    if scheme not in ("http", "https") or not host:
        return None
    # 端口
    try:
        port = parts.port
    except ValueError:
        return None

    default_port = 443 if scheme  == "https" else 80
    if port is None or port == default_port:
        netloc = host
    else:
        netloc = f"{host}:{port}"
    # 路径
    path = parts.path or "/"
    return urlunsplit(
        (
            scheme,
            netloc,
            path,
            parts.query,
            "",
        )
    )

# 读取数据
data_path = r"..\data\interim\day04\PhiUSIIL_url_label_provenance.csv"
df = pd.read_csv(data_path)
# 将所有url_raw规范化放到url_canonical中
df["url_canonical"] = df["url_raw"].map(normalize_url)

label_counts = df.groupby("url_canonical")["label"].nunique()
conflicts = label_counts[label_counts > 1]
conflict_rows = df[
    df["url_canonical"].isin(conflicts.index)
]

clean_df = df[
    ~df["url_canonical"].isin(conflicts.index)
].copy()
before_dedup = len(clean_df)
clean_df = clean_df.drop_duplicates(
    subset=["url_canonical"],
    keep="first",
)
clean_df["domain"] = clean_df["url_canonical"].map(
    get_registrable_domain
)

# 给每个域名分配一个固定分组
def assign_split(domain):
    digest = hashlib.sha256(
        domain.encode("utf-8")
    ).digest()

    bucket = int.from_bytes(
        digest[:8], "big"
    ) % 100

    if bucket < 70:
        return "train"
    if bucket < 85:
        return "validation"
    return "test"

clean_df["split"] = clean_df["domain"].map(assign_split)
print(clean_df["split"].value_counts())
train_domains = set(
    clean_df.loc[
        clean_df["split"] == "train",
        "domain",
    ]
)

validation_domains = set(
    clean_df.loc[
        clean_df["split"] == "validation",
        "domain",
    ]
)

test_domains = set(
    clean_df.loc[
        clean_df["split"] == "test",
        "domain",
    ]
)

output_dir = Path(r"..\data\processed\day05")

output_dir.mkdir(
    parents=True,
    exist_ok=True,
)

clean_columns = [
    "url_raw",
    "url_canonical",
    "domain",
    "label",
    "label_source",
    "source",
    "collected_at",
    "split",
]

clean_df = clean_df[clean_columns]

output_path = output_dir / "clean_urls.csv"

clean_df.to_csv(
    output_path,
    index=False,
    encoding="utf-8",
)

print("清洗数据已保存：", output_path)

label_stats = pd.crosstab(
    clean_df["split"],
    clean_df["label"],
)

print(label_stats)

label_stats.to_csv(
    output_dir / "label_stats.csv",
    index=True,
    encoding="utf-8",
)

split_rows = {
    str(key): int(value)
    for key, value in clean_df["split"].value_counts().items()
}

split_domains = {
    str(key): int(value)
    for key, value in clean_df.groupby("split")["domain"].nunique().items()
}

report = {
    "schema_version": 1,
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "source_file": data_path,
    "input_rows": int(len(df)),
    "normalization_failures": int(
        df["url_canonical"].isna().sum()
    ),
    "conflict_urls": int(len(conflicts)),
    "conflict_rows_removed": int(len(df) - before_dedup),
    "duplicate_rows_removed": int(
        before_dedup - len(clean_df)
    ),
    "final_rows": int(len(clean_df)),
    "unique_canonical_urls": int(
        clean_df["url_canonical"].nunique()
    ),
    "unique_domains": int(clean_df["domain"].nunique()),
    "split_method": "sha256(domain) modulo 100; 70/15/15",
    "split_rows": split_rows,
    "split_domains": split_domains,
    "domain_overlap_checks": {
        "train_validation": len(
            train_domains & validation_domains
        ),
        "train_test": len(train_domains & test_domains),
        "validation_test": len(
            validation_domains & test_domains
        ),
    },
}

report_path = output_dir / "split_report.json"

with report_path.open(
    "w",
    encoding="utf-8",
) as file:
    json.dump(
        report,
        file,
        ensure_ascii=False,
        indent=2,
    )

print("切分报告已保存：", report_path)