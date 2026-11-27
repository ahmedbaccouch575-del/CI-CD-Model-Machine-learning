from src.train import train


def test_train_creates_artifacts_and_good_accuracy(tmp_path):
    acc = train(str(tmp_path))
    assert acc >= 0.85
    assert (tmp_path / "model.joblib").exists()
    assert (tmp_path / "metrics.json").exists()
