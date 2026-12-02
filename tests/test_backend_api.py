"""Integration tests for the Q-DruGenius FastAPI backend (reusing real ML & SQLite modules)."""

from fastapi.testclient import TestClient

from backend.main import app

ASPIRIN_SMILES = "CC(=O)OC1=CC=CC=C1C(=O)O"
CAFFEINE_SMILES = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"


def test_health_and_system_status(tmp_path, monkeypatch):
    monkeypatch.setenv("QDG_HISTORY_DB_PATH", str(tmp_path / "api_test.db"))
    with TestClient(app) as client:
        r_health = client.get("/api/health")
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "ok"
        assert r_health.json()["models_loaded"] is True

        r_status = client.get("/api/system/status")
        assert r_status.status_code == 200
        data = r_status.json()
        assert data["overall_status"] == "Ready"
        assert data["ready_checks"] == data["total_checks"] == 7
        for chk in data["checks"]:
            assert "C:\\" not in chk["Details"]
            assert "sreev" not in chk["Details"]


def test_molecule_validate_and_descriptors(tmp_path, monkeypatch):
    monkeypatch.setenv("QDG_HISTORY_DB_PATH", str(tmp_path / "api_test.db"))
    with TestClient(app) as client:
        r_val = client.post("/api/molecule/validate", json={"smiles": ASPIRIN_SMILES, "molecule_name": "Aspirin"})
        assert r_val.status_code == 200
        j = r_val.json()
        assert j["canonical_smiles"] == "CC(=O)Oc1ccccc1C(=O)O"
        assert j["formula"] == "C9H8O4"
        assert j["svg"] and "<svg" in j["svg"]

        r_desc = client.post("/api/molecule/descriptors", json={"smiles": ASPIRIN_SMILES, "molecule_name": "Aspirin"})
        assert r_desc.status_code == 200
        d = r_desc.json()
        assert len(d["training_descriptors"]) == 8
        assert d["morgan_fingerprint"]["radius"] == 2
        assert d["morgan_fingerprint"]["n_bits"] == 2048
        assert d["morgan_fingerprint"]["active_bits"] > 0

        r_bad = client.post("/api/molecule/validate", json={"smiles": "C1CC"})
        assert r_bad.status_code == 400
        assert "Traceback" not in r_bad.json()["detail"]


def test_single_predict_history_idempotency_and_pdf_reports(tmp_path, monkeypatch):
    monkeypatch.setenv("QDG_HISTORY_DB_PATH", str(tmp_path / "api_test.db"))
    with TestClient(app) as client:
        payload = {
            "smiles": ASPIRIN_SMILES,
            "molecule_name": "Aspirin",
            "save_to_history": True,
            "idempotency_key": "test-idem-key-1",
        }
        r1 = client.post("/api/predict/single", json=payload)
        assert r1.status_code == 200
        res1 = r1.json()
        assert res1["saved_to_history"] is True
        rid = res1["record_id"]
        assert rid
        assert len(res1["classification_results"]) == 13
        assert len(res1["regression_results"]) == 9

        # Same idempotency_key must NOT create a duplicate SQLite record
        r2 = client.post("/api/predict/single", json=payload)
        assert r2.status_code == 200
        assert r2.json()["record_id"] == rid

        r_hist = client.get("/api/history", params={"search": "Aspirin"})
        assert r_hist.status_code == 200
        assert r_hist.json()["total"] == 1

        r_detail = client.get(f"/api/history/{rid}")
        assert r_detail.status_code == 200
        assert len(r_detail.json()["classification_results"]) == 13
        assert len(r_detail.json()["regression_results"]) == 9

        # Single-molecule PDF from saved record
        r_pdf = client.get(f"/api/reports/{rid}")
        assert r_pdf.status_code == 200
        assert r_pdf.headers["content-type"] == "application/pdf"
        assert r_pdf.content.startswith(b"%PDF")

        # Dashboard summary reflects saved record
        r_dash = client.get("/api/dashboard/summary")
        assert r_dash.status_code == 200
        assert r_dash.json()["summary"]["total_records"] == 1
        assert len(r_dash.json()["endpoints_rows"]) == 22

        # Delete record
        r_del = client.delete(f"/api/history/{rid}")
        assert r_del.status_code == 200
        assert r_del.json()["deleted"] is True
        assert client.get(f"/api/history/{rid}").status_code == 404


def test_batch_screening_models_metrics_and_batch_pdf(tmp_path, monkeypatch):
    monkeypatch.setenv("QDG_HISTORY_DB_PATH", str(tmp_path / "api_test.db"))
    with TestClient(app) as client:
        csv_data = (
            "Name,SMILES\n"
            f"Aspirin,{ASPIRIN_SMILES}\n"
            "InvalidRow,C1CC\n"
            f"Caffeine,{CAFFEINE_SMILES}\n"
        ).encode("utf-8")

        r_batch = client.post(
            "/api/predict/batch",
            files={"file": ("screen.csv", csv_data, "text/csv")},
        )
        assert r_batch.status_code == 200
        b = r_batch.json()
        assert b["total_molecules"] == 3
        assert b["valid_molecules"] == 2
        assert b["invalid_molecules"] == 1
        assert len(b["endpoints"]) == 22
        assert len(b["combined_rows"]) == 3

        # Batch summary PDF export from payload
        r_bpdf = client.post(
            "/api/reports/batch",
            json={
                "source_filename": b["source_filename"],
                "total_molecules": b["total_molecules"],
                "valid_molecules": b["valid_molecules"],
                "invalid_molecules": b["invalid_molecules"],
                "processing_status": b["processing_status"],
                "invalid_rows": b["invalid_rows"],
                "combined_rows": b["combined_rows"],
            },
        )
        assert r_bpdf.status_code == 200
        assert r_bpdf.content.startswith(b"%PDF")

        # Verified model metrics & comparison endpoints
        r_metrics = client.get("/api/models/metrics")
        assert r_metrics.status_code == 200
        assert r_metrics.json()["validation_molecules"] == 8046

        r_cmp = client.get("/api/models/comparison")
        assert r_cmp.status_code == 200
        assert r_cmp.json()["project_stats"]["qubits"] == 8


VERCEL_FRONTEND_ORIGIN = "https://q-dru-genius-hzgexlv99-korrapati-sreevarshinis-projects.vercel.app"


def test_cors_preflight_and_vercel_origin_requests(tmp_path, monkeypatch):
    monkeypatch.setenv("QDG_HISTORY_DB_PATH", str(tmp_path / "cors_test.db"))
    with TestClient(app) as client:
        # 1. Preflight OPTIONS for POST with Content-Type and Authorization headers
        r_opt_post = client.options(
            "/api/predict/single",
            headers={
                "Origin": VERCEL_FRONTEND_ORIGIN,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type, Authorization",
            },
        )
        assert r_opt_post.status_code == 200
        assert r_opt_post.headers.get("access-control-allow-origin") == VERCEL_FRONTEND_ORIGIN
        assert r_opt_post.headers.get("access-control-allow-origin") != "*"
        assert r_opt_post.headers.get("access-control-allow-credentials") == "true"
        allowed_methods = {
            m.strip().upper()
            for m in r_opt_post.headers.get("access-control-allow-methods", "").split(",")
            if m.strip()
        }
        assert {"GET", "POST", "DELETE", "OPTIONS"}.issubset(allowed_methods)
        allowed_headers = {
            h.strip().lower()
            for h in r_opt_post.headers.get("access-control-allow-headers", "").split(",")
            if h.strip()
        }
        assert {"content-type", "authorization"}.issubset(allowed_headers)

        # 2. Preflight OPTIONS for DELETE method
        r_opt_del = client.options(
            "/api/history/nonexistent-id",
            headers={
                "Origin": VERCEL_FRONTEND_ORIGIN,
                "Access-Control-Request-Method": "DELETE",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        assert r_opt_del.status_code == 200
        assert r_opt_del.headers.get("access-control-allow-origin") == VERCEL_FRONTEND_ORIGIN
        assert r_opt_del.headers.get("access-control-allow-credentials") == "true"

        # 3. Actual cross-origin GET and POST requests from Vercel origin
        r_get = client.get("/api/health", headers={"Origin": VERCEL_FRONTEND_ORIGIN})
        assert r_get.status_code == 200
        assert r_get.headers.get("access-control-allow-origin") == VERCEL_FRONTEND_ORIGIN
        assert r_get.headers.get("access-control-allow-credentials") == "true"

        r_post = client.post(
            "/api/molecule/validate",
            headers={"Origin": VERCEL_FRONTEND_ORIGIN, "Content-Type": "application/json"},
            json={"smiles": ASPIRIN_SMILES, "molecule_name": "Aspirin"},
        )
        assert r_post.status_code == 200
        assert r_post.headers.get("access-control-allow-origin") == VERCEL_FRONTEND_ORIGIN
        assert r_post.headers.get("access-control-allow-credentials") == "true"

        # 4. Unauthorized third-party origin must not receive CORS allow header
        r_blocked = client.options(
            "/api/health",
            headers={
                "Origin": "https://unauthorized.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert "access-control-allow-origin" not in r_blocked.headers


def test_cors_settings_env_handling_and_no_wildcard(monkeypatch):
    from backend.core.settings import get_cors_origins

    monkeypatch.delenv("QDG_CORS_ORIGINS", raising=False)
    defaults = get_cors_origins()
    assert VERCEL_FRONTEND_ORIGIN in defaults
    assert "http://localhost:5173" in defaults
    assert "*" not in defaults

    monkeypatch.setenv("QDG_CORS_ORIGINS", "https://preview.example.com/, *, http://localhost:5173")
    custom = get_cors_origins()
    assert "https://preview.example.com" in custom
    assert VERCEL_FRONTEND_ORIGIN in custom
    assert "http://localhost:5173" in custom
    assert "*" not in custom

