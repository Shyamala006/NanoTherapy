"""API contract: the endpoints must never overstate what exists."""
import pytest
from fastapi.testclient import TestClient

from api.main import DISCLAIMER, app

client = TestClient(app)


def test_health_reports_real_counts():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["trained_models"] == len(body["trained_task_ids"])
    assert body["disclaimer"] == DISCLAIMER


def test_models_lists_every_task_with_a_status():
    body = client.get("/api/v1/models").json()
    assert body["models"]
    for m in body["models"]:
        assert m["status"] in {
            "TRAINED_AND_EVALUATED", "DATA_AVAILABLE_NOT_TRAINED",
            "EDUCATIONAL_ONLY", "UNAVAILABLE",
        }
        # An untrained task must not carry metrics.
        if m["status"] != "TRAINED_AND_EVALUATED":
            assert m["metrics"] is None, f"{m['task_id']} is untrained but has metrics"
        assert m["label_semantics"]


def test_contexts_always_returns_all_six():
    body = client.get("/api/v1/contexts").json()
    assert {c["context"] for c in body["contexts"]} == {
        "blood", "lung", "skin", "brain", "liver", "bone"}


def test_analyze_on_unknown_task_is_404():
    r = client.post("/api/v1/analyze/nope", files={"file": ("a.png", b"x", "image/png")})
    assert r.status_code == 404


def test_analyze_on_untrained_task_is_409_not_a_fake_result():
    from ml.registry import STATUS_TRAINED, load_registry
    reg = load_registry(refresh=True)
    untrained = [t for t in reg.tasks.values() if t.effective_status() != STATUS_TRAINED]
    if not untrained:
        pytest.skip("every task is trained")
    r = client.post(f"/api/v1/analyze/{untrained[0].task_id}",
                    files={"file": ("a.png", b"x", "image/png")})
    assert r.status_code == 409
    assert "model_unavailable" in r.text


def test_analyze_rejects_a_non_image_on_a_trained_task():
    from ml.registry import STATUS_TRAINED, load_registry
    reg = load_registry(refresh=True)
    trained = [t for t in reg.tasks.values() if t.effective_status() == STATUS_TRAINED]
    if not trained:
        pytest.skip("no trained model yet")
    r = client.post(f"/api/v1/analyze/{trained[0].task_id}",
                    files={"file": ("a.txt", b"definitely not an image", "text/plain")})
    assert r.status_code == 422
    assert r.json()["error"] == "invalid_image"


def test_evidence_catalogue_is_not_a_recommender():
    body = client.get("/api/v1/evidence/nanomedicine").json()
    assert "not_a_recommender" in body
    assert body["foundational_caveat"]["sources"]
    for entry in body["entries"]:
        for s in entry["sources"]:
            assert s["doi_url"].startswith("https://doi.org/")


def test_simulation_config_marks_animated_values_as_illustrative():
    body = client.get("/api/v1/simulation/config").json()
    assert "tumour_viability_pct" in body["illustrative_fields"]
    assert body["disclaimer"] == DISCLAIMER
