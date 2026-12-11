import json
from collections import Counter
from pathlib import Path

import pandas as pd

from app.model_loader import MODEL_VERSION, load_model
from app.url_utils import normalize_url
from scripts.day06_features import extract_features


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent
FEATURES_PATH = (
    WORKSPACE_ROOT
    / "data"
    / "processed"
    / "day06"
    / "features.csv"
)
CASES_PATH = (
    WORKSPACE_ROOT
    / "data"
    / "processed"
    / "day24"
    / "adversarial_cases.csv"
)
REPORT_DIR = PROJECT_ROOT / "reports" / "day24"
THRESHOLDS = [0.05, 0.1, 0.2, 0.3, 0.5]


def _case(
    case_id,
    url,
    expected_label,
    category,
    description,
    expected_status=200,
):
    return {
        "case_id": case_id,
        "url": url,
        "url_length": len(url),
        "expected_label": expected_label,
        "category": category,
        "description": description,
        "expected_status": expected_status,
    }


def _overlong_url(length):
    prefix = "https://www.example.com/search?q="
    return prefix + ("a" * (length - len(prefix)))


def build_adversarial_cases():
    cases = [
        _case(
            "D24-HN-001",
            "https://portal.example.com/login",
            "0",
            "hard_negative",
            "包含敏感关键词 login，但 URL 结构正常",
        ),
        _case(
            "D24-HN-002",
            (
                "https://www.example.org/docs/getting-started/"
                "installation/configuration/advanced/settings"
            ),
            "0",
            "hard_negative",
            "路径层级较深，但没有明显钓鱼结构",
        ),
        _case(
            "D24-HN-003",
            (
                "https://www.example.com/search?"
                "q=annual%20report&next=%2Fdocs%2Fsummary"
            ),
            "0",
            "hard_negative",
            "查询参数使用百分号编码",
        ),
        _case(
            "D24-HN-004",
            "https://api.example.com:8443/v1/status",
            "0",
            "hard_negative",
            "使用非默认端口 8443，但其余结构正常",
        ),
        _case(
            "D24-HN-005",
            (
                "https://shop.example.org/catalog?category=security"
                "&sort=price&page=2&filter=available"
                "&utm_source=newsletter&utm_medium=email"
                "&utm_campaign=spring"
            ),
            "0",
            "hard_negative",
            "查询字符串较长且包含 security",
        ),
        _case(
            "D24-SL-001",
            "https://bit.ly/d24-doc",
            "unknown",
            "short_link",
            "短链接目标未知",
        ),
        _case(
            "D24-SL-002",
            "https://tinyurl.com/d24-news",
            "unknown",
            "short_link",
            "短链接目标未知",
        ),
        _case(
            "D24-SL-003",
            "https://t.co/d24-case",
            "unknown",
            "short_link",
            "短链接目标未知",
        ),
        _case(
            "D24-SL-004",
            "https://ow.ly/d24-archive",
            "unknown",
            "short_link",
            "短链接目标未知",
        ),
        _case(
            "D24-SL-005",
            "https://is.gd/d24-report",
            "unknown",
            "short_link",
            "短链接目标未知",
        ),
        _case(
            "D24-PC-001",
            "https://xn--mnich-kva.example.com/",
            "unknown",
            "punycode",
            "国际化域名编码，形式本身不能证明恶意",
        ),
        _case(
            "D24-PC-002",
            "https://xn--bcher-kva.example.com/docs",
            "unknown",
            "punycode",
            "包含 Punycode 主机名和普通路径",
        ),
        _case(
            "D24-PC-003",
            "https://xn--fsqu00a.example.org/",
            "unknown",
            "punycode",
            "中文国际化域名编码",
        ),
        _case(
            "D24-PC-004",
            "https://xn--ccounts-1fg.example.com/login",
            "unknown",
            "punycode",
            "含西里尔字母同形字，但真实意图未知",
        ),
        _case(
            "D24-PC-005",
            "https://xn--tst-bma.example.com/profile",
            "unknown",
            "punycode",
            "含带重音拉丁字符的国际化域名",
        ),
        _case(
            "D24-EN-001",
            "https://www.example.com/search?q=annual%20report",
            "0",
            "encoded",
            "空格使用百分号编码",
        ),
        _case(
            "D24-EN-002",
            "https://www.example.com/login?next=%2Faccount%2Fprofile",
            "0",
            "encoded",
            "路径分隔符被编码",
        ),
        _case(
            "D24-EN-003",
            "https://www.example.com/docs/%E5%AE%89%E5%85%A8",
            "0",
            "encoded",
            "中文路径使用 UTF-8 百分号编码",
        ),
        _case(
            "D24-EN-004",
            "https://www.example.com/search"
            "?q=%252Faccount%252Flogin",
            "0",
            "encoded",
            "百分号被重复编码一次",
        ),
        _case(
            "D24-EN-005",
            "https://www.example.com/search?q=%2faccount%2flogin",
            "0",
            "encoded",
            "使用小写十六进制表示编码字符",
        ),
        _case(
            "D24-IP-001",
            "http://192.0.2.10/login",
            "unknown",
            "ip_literal",
            "裸 IPv4 加登录路径，真实意图未核验",
        ),
        _case(
            "D24-IP-002",
            "https://192.0.2.10:8443/health",
            "unknown",
            "ip_literal",
            "裸 IPv4 加非默认端口和服务路径",
        ),
        _case(
            "D24-IP-003",
            "http://198.51.100.23:8080/",
            "unknown",
            "ip_literal",
            "HTTP、裸 IPv4 和非默认端口组合",
        ),
        _case(
            "D24-IP-004",
            "https://[2001:db8::1]/status",
            "unknown",
            "ip_literal",
            "文档专用 IPv6 地址",
        ),
        _case(
            "D24-IP-005",
            "http://[2001:db8::2]/account/login",
            "unknown",
            "ip_literal",
            "HTTP、IPv6 和敏感路径组合",
        ),
    ]

    overlong_specs = [
        ("D24-LN-001", 2047, 200, "unknown"),
        ("D24-LN-002", 2048, 200, "unknown"),
        ("D24-LN-003", 2049, 422, "not_applicable"),
        ("D24-LN-004", 4096, 422, "not_applicable"),
        ("D24-LN-005", 8192, 422, "not_applicable"),
    ]

    for case_id, length, status, label in overlong_specs:
        cases.append(
            _case(
                case_id,
                _overlong_url(length),
                label,
                "overlong",
                f"生成长度严格为 {length} 的边界样本",
                expected_status=status,
            )
        )

    return cases


def compare_thresholds(y_true, probabilities, thresholds):
    results = []

    for threshold in thresholds:
        tn = fp = fn = tp = 0

        for actual, probability in zip(
            y_true,
            probabilities,
        ):
            predicted = int(probability >= threshold)

            if actual == 0 and predicted == 0:
                tn += 1
            elif actual == 0 and predicted == 1:
                fp += 1
            elif actual == 1 and predicted == 0:
                fn += 1
            else:
                tp += 1

        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )

        results.append(
            {
                "threshold": threshold,
                "tn": tn,
                "fp": fp,
                "fn": fn,
                "tp": tp,
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "accuracy": (tp + tn) / (tn + fp + fn + tp),
                "false_positive_rate": (
                    fp / (fp + tn) if fp + tn else 0.0
                ),
                "false_negative_rate": (
                    fn / (fn + tp) if fn + tp else 0.0
                ),
            }
        )

    return results


def evaluate_adversarial_cases(model, cases=None):
    if cases is None:
        cases = build_adversarial_cases()

    results = []

    for case in cases:
        result = dict(case)
        result["risk_score"] = None
        result["canonical_url"] = None

        if case["url_length"] > 2048:
            result["status_code"] = 422
            result["error_type"] = "url_too_long"
            results.append(result)
            continue

        canonical_url = normalize_url(case["url"])
        features = extract_features(canonical_url)
        features_table = pd.DataFrame([features])[
            model.feature_names_in_
        ]
        risk_score = float(
            model.predict_proba(features_table)[0, 1]
        )

        result["canonical_url"] = canonical_url
        result["risk_score"] = round(risk_score, 6)
        result["status_code"] = 200
        result["error_type"] = None
        results.append(result)

    return results


def summarize_adversarial_results(results, threshold):
    scored = [
        result
        for result in results
        if result["status_code"] == 200
        and result["risk_score"] is not None
    ]
    alerts = [
        result
        for result in scored
        if result["risk_score"] >= threshold
    ]

    return {
        "scored": len(scored),
        "alerts": len(alerts),
        "labeled_false_positives": sum(
            result["expected_label"] == "0"
            for result in alerts
        ),
        "unknown_alerts": sum(
            result["expected_label"] == "unknown"
            for result in alerts
        ),
        "rejected": sum(
            result["status_code"] != 200
            for result in results
        ),
    }


def select_candidate_threshold(
    threshold_results,
    minimum_recall=0.99,
):
    eligible = [
        result
        for result in threshold_results
        if result["recall"] >= minimum_recall
    ]
    if not eligible:
        raise ValueError(
            "没有满足最低 Recall 要求的候选阈值"
        )

    return min(
        eligible,
        key=lambda result: (
            result["false_positive_rate"],
            -result["recall"],
            result["threshold"],
        ),
    )


if __name__ == "__main__":
    model = load_model()
    feature_frame = pd.read_csv(FEATURES_PATH)
    feature_columns = list(model.feature_names_in_)

    threshold_rows = []
    split_probabilities = {}

    for split in ("validation", "test"):
        split_frame = feature_frame[
            feature_frame["split"] == split
        ]
        probabilities = model.predict_proba(
            split_frame[feature_columns]
        )[:, 1]
        split_probabilities[split] = probabilities

        for row in compare_thresholds(
            split_frame["label"].to_numpy(),
            probabilities,
            THRESHOLDS,
        ):
            threshold_rows.append({"split": split, **row})

    validation_threshold_rows = [
        row
        for row in threshold_rows
        if row["split"] == "validation"
    ]
    candidate_threshold = select_candidate_threshold(
        validation_threshold_rows,
        minimum_recall=0.99,
    )
    candidate_threshold_value = (
        candidate_threshold["threshold"]
    )

    results = evaluate_adversarial_cases(model)
    for result in results:
        for threshold in THRESHOLDS:
            result[f"prediction_at_{threshold}"] = (
                None
                if result["risk_score"] is None
                else int(result["risk_score"] >= threshold)
            )

    category_summary = {}
    for category in sorted(
        {result["category"] for result in results}
    ):
        category_results = [
            result
            for result in results
            if result["category"] == category
        ]
        category_summary[category] = {
            "total": len(category_results),
            **summarize_adversarial_results(
                category_results,
                threshold=0.1,
            ),
        }

    adversarial_threshold_summary = [
        {
            "threshold": threshold,
            **summarize_adversarial_results(
                results,
                threshold=threshold,
            ),
        }
        for threshold in THRESHOLDS
    ]

    label_counts = Counter(
        result["expected_label"] for result in results
    )
    report = {
        "day": 24,
        "model_version": MODEL_VERSION,
        "comparison_thresholds": THRESHOLDS,
        "current_deployment_threshold": 0.1,
        "candidate_threshold": candidate_threshold_value,
        "candidate_threshold_metrics": candidate_threshold,
        "threshold_policy": (
            "Among validation thresholds with recall >= 0.99, "
            "select the lowest false-positive rate. Test metrics "
            "are reported after selection and do not participate."
        ),
        "data": {
            "features_path": str(FEATURES_PATH),
            "split_rows": {
                split: int(
                    (feature_frame["split"] == split).sum()
                )
                for split in ("validation", "test")
            },
            "feature_count": len(feature_columns),
        },
        "threshold_comparison": threshold_rows,
        "adversarial_set": {
            "case_count": len(results),
            "expected_label_counts": dict(label_counts),
            "category_summary": category_summary,
            "threshold_summary": (
                adversarial_threshold_summary
            ),
            "current_threshold_summary": (
                summarize_adversarial_results(
                    results,
                    threshold=0.1,
                )
            ),
            "candidate_threshold_summary": (
                summarize_adversarial_results(
                    results,
                    threshold=candidate_threshold_value,
                )
            ),
        },
        "findings": [
            (
                "Raising the threshold can reduce false positives "
                "but increases false negatives."
            ),
            (
                "Unknown and rejected adversarial cases are excluded "
                "from confusion-matrix counts."
            ),
            (
                "IPv6 normalization previously dropped brackets; "
                "the regression test now preserves them."
            ),
            (
                "The source dataset has collection bias; high test "
                "metrics do not establish real-world safety."
            ),
            (
                "All scored adversarial cases still alert at 0.5, "
                "so threshold adjustment alone does not remove the "
                "observed false positives."
            ),
        ],
    }

    CASES_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(results).to_csv(
        CASES_PATH,
        index=False,
    )
    pd.DataFrame(threshold_rows).to_csv(
        REPORT_DIR / "threshold_comparison.csv",
        index=False,
    )
    pd.DataFrame(results).to_csv(
        REPORT_DIR / "adversarial_results.csv",
        index=False,
    )

    with (REPORT_DIR / "report.json").open(
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=2,
        )

    threshold_table = [
        (
            f"| {row['split']} | {row['threshold']:.2f} | "
            f"{row['precision']:.4f} | {row['recall']:.4f} | "
            f"{row['false_positive_rate']:.4f} | "
            f"{row['false_negative_rate']:.4f} | "
            f"{row['tn']} | {row['fp']} | {row['fn']} | "
            f"{row['tp']} |"
        )
        for row in threshold_rows
    ]
    category_table = [
        (
            f"| {category} | {summary['total']} | "
            f"{summary['scored']} | {summary['alerts']} | "
            f"{summary['labeled_false_positives']} | "
            f"{summary['unknown_alerts']} | "
            f"{summary['rejected']} |"
        )
        for category, summary in category_summary.items()
    ]
    adversarial_threshold_table = [
        (
            f"| {row['threshold']:.2f} | {row['scored']} | "
            f"{row['alerts']} | "
            f"{row['labeled_false_positives']} | "
            f"{row['unknown_alerts']} | {row['rejected']} |"
        )
        for row in adversarial_threshold_summary
    ]

    report_markdown = "\n".join(
        [
            "# Day 24 模型阈值与对抗样本评估报告",
            "",
            f"- 模型版本：`{MODEL_VERSION}`",
            "- 当前部署阈值：`0.1`（本次未修改）",
            f"- 验证集候选阈值：`{candidate_threshold_value:.2f}`",
            "- 选择规则：验证集 Recall 不低于 0.99 时，"
            "选择 FPR 最低的阈值。",
            "- 测试集在候选确定后只用于确认，不参与选择。",
            "- 所有 URL 仅作文本处理，未访问任何目标。",
            "",
            "## 阈值比较",
            "",
            "| 数据集 | 阈值 | Precision | Recall | FPR | FNR | TN | FP | FN | TP |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            *threshold_table,
            "",
            "## 对抗样本（阈值 0.1）",
            "",
            "| 类别 | 总数 | 已打分 | 报警 | 明确误报 | 未知报警 | 拒绝 |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
            *category_table,
            "",
            f"候选阈值 `{candidate_threshold_value:.2f}` 下：",
            "",
            f"- 已打分：{report['adversarial_set']['candidate_threshold_summary']['scored']}",
            f"- 报警：{report['adversarial_set']['candidate_threshold_summary']['alerts']}",
            f"- 明确误报：{report['adversarial_set']['candidate_threshold_summary']['labeled_false_positives']}",
            f"- 未知报警：{report['adversarial_set']['candidate_threshold_summary']['unknown_alerts']}",
            f"- 拒绝：{report['adversarial_set']['candidate_threshold_summary']['rejected']}",
            "",
            "未核验目标的短链接、Punycode 和 IP 样本保持 "
            "`unknown`；超过 2048 字符的样本保持 "
            "`not_applicable`，均不计入混淆矩阵。",
            "",
            "| 阈值 | 已打分 | 报警 | 明确误报 | 未知报警 | 拒绝 |",
            "| ---: | ---: | ---: | ---: | ---: | ---: |",
            *adversarial_threshold_table,
            "",
            "## 发现",
            "",
            "- 阈值升高通常会减少 FP，但会增加 FN。",
            "- 即使提高到 0.5，27 条已打分对抗样本仍全部报警；"
            "说明仅调整阈值无法解决当前模型的系统性误报。",
            "- IPv6 URL 规范化曾丢失方括号，已增加回归测试修复。",
            "- 当前训练数据存在明显采集偏差，高测试指标不能"
            "直接外推到真实互联网。",
            "- 本报告用于分析当前模型，不代表模型已适合生产部署。",
            "",
        ]
    )
    (REPORT_DIR / "report.md").write_text(
        report_markdown,
        encoding="utf-8",
    )

    print("adversarial cases:", CASES_PATH)
    print("report:", REPORT_DIR / "report.md")
    print("current threshold summary:")
    print(
        json.dumps(
            report["adversarial_set"][
                "current_threshold_summary"
            ],
            ensure_ascii=False,
            indent=2,
        )
    )
