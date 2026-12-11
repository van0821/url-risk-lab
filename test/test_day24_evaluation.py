from collections import Counter

from app.model_loader import load_model
from scripts.day24_evaluate import (
    THRESHOLDS,
    build_adversarial_cases,
    compare_thresholds,
    evaluate_adversarial_cases,
    select_candidate_threshold,
    summarize_adversarial_results,
)


def test_adversarial_cases_cover_six_categories():
    cases = build_adversarial_cases()

    assert len(cases) == 30
    assert len({case["case_id"] for case in cases}) == 30
    assert Counter(case["category"] for case in cases) == {
        "encoded": 5,
        "hard_negative": 5,
        "ip_literal": 5,
        "overlong": 5,
        "punycode": 5,
        "short_link": 5,
    }
    assert all(
        case["expected_label"]
        in {"0", "1", "unknown", "not_applicable"}
        for case in cases
    )


def test_overlong_cases_have_exact_boundary_lengths():
    overlong_cases = [
        case
        for case in build_adversarial_cases()
        if case["category"] == "overlong"
    ]

    assert [case["url_length"] for case in overlong_cases] == [
        2047,
        2048,
        2049,
        4096,
        8192,
    ]
    assert [len(case["url"]) for case in overlong_cases] == [
        2047,
        2048,
        2049,
        4096,
        8192,
    ]
    assert [
        case["expected_status"] for case in overlong_cases
    ] == [200, 200, 422, 422, 422]
    assert [
        case["expected_label"] for case in overlong_cases
    ] == [
        "unknown",
        "unknown",
        "not_applicable",
        "not_applicable",
        "not_applicable",
    ]


def test_threshold_comparison_recomputes_confusion_matrix():
    results = compare_thresholds(
        y_true=[0, 0, 1, 1],
        probabilities=[0.05, 0.30, 0.10, 0.60],
        thresholds=[0.1, 0.5],
    )

    assert THRESHOLDS == [0.05, 0.1, 0.2, 0.3, 0.5]
    assert results[0]["threshold"] == 0.1
    assert (
        results[0]["tn"],
        results[0]["fp"],
        results[0]["fn"],
        results[0]["tp"],
    ) == (1, 1, 0, 2)
    assert results[1]["threshold"] == 0.5
    assert (
        results[1]["tn"],
        results[1]["fp"],
        results[1]["fn"],
        results[1]["tp"],
    ) == (2, 0, 1, 1)


def test_adversarial_evaluation_skips_overlong_urls():
    results = evaluate_adversarial_cases(load_model())
    by_id = {result["case_id"]: result for result in results}

    assert len(results) == 30
    assert by_id["D24-HN-001"]["status_code"] == 200
    assert isinstance(by_id["D24-HN-001"]["risk_score"], float)
    assert by_id["D24-LN-002"]["status_code"] == 200
    assert by_id["D24-LN-003"]["status_code"] == 422
    assert by_id["D24-LN-003"]["risk_score"] is None
    assert by_id["D24-LN-004"]["status_code"] == 422
    assert by_id["D24-LN-005"]["status_code"] == 422


def test_summary_excludes_unknown_and_rejected_cases():
    summary = summarize_adversarial_results(
        results=[
            {
                "expected_label": "0",
                "risk_score": 0.8,
                "status_code": 200,
            },
            {
                "expected_label": "unknown",
                "risk_score": 0.9,
                "status_code": 200,
            },
            {
                "expected_label": "not_applicable",
                "risk_score": None,
                "status_code": 422,
            },
        ],
        threshold=0.1,
    )

    assert summary["scored"] == 2
    assert summary["alerts"] == 2
    assert summary["labeled_false_positives"] == 1
    assert summary["unknown_alerts"] == 1
    assert summary["rejected"] == 1


def test_candidate_threshold_minimizes_fpr_with_recall_floor():
    selected = select_candidate_threshold(
        [
            {
                "threshold": 0.1,
                "recall": 0.9940,
                "false_positive_rate": 0.0089,
            },
            {
                "threshold": 0.5,
                "recall": 0.9935,
                "false_positive_rate": 0.0005,
            },
            {
                "threshold": 0.8,
                "recall": 0.9800,
                "false_positive_rate": 0.0001,
            },
        ],
        minimum_recall=0.99,
    )

    assert selected["threshold"] == 0.5
