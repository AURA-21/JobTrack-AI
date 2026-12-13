import importlib

from fastapi.testclient import TestClient


def test_application_crud_stats_and_filter(tmp_path, monkeypatch):
    import main
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "test.db")
    with TestClient(main.app) as client:
        payload = {"company": "Acme", "role": "Engineer", "location": "Remote", "application_date": "2026-06-02", "salary": 120000, "status": "Interview", "interview_date": "2026-06-20"}
        created = client.post("/api/applications", json=payload)
        assert created.status_code == 201
        app_id = created.json()["id"]
        assert client.get("/api/applications?search=acme&status=Interview").json()[0]["company"] == "Acme"
        assert client.get("/api/stats").json()["by_status"]["Interview"] == 1
        payload["status"] = "Selected"
        assert client.put(f"/api/applications/{app_id}", json=payload).json()["status"] == "Selected"
        assert client.delete(f"/api/applications/{app_id}").status_code == 204
        assert client.get("/api/stats").json()["total"] == 0


def test_validation_and_missing_record(tmp_path, monkeypatch):
    import main
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "test.db")
    with TestClient(main.app) as client:
        bad = {"company": " ", "role": "Engineer", "location": "Remote", "application_date": "2026-01-01"}
        assert client.post("/api/applications", json=bad).status_code == 422
        assert client.delete("/api/applications/999").status_code == 404
