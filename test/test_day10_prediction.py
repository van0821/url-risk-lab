from app.model_loader import load_model
from app.prediction_service import predict_url


def test_same_url_produces_stable_result():
    model = load_model()
    url = "https://www.example.com/"

    results = [
        predict_url(model, url)
        for _ in range(50)
    ]

    assert len(set(results)) == 1