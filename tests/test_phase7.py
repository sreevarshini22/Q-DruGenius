"""Tests for Phase 7: Deployment Readiness, UX, Health Checks, and Reliability."""

import importlib
from pathlib import Path
import tomllib

import pytest

from config.settings import BASE_DIR, PAGES
import utils.prediction as prediction_mod
from utils.health import get_system_health_status
from utils.history_manager import HistoryManagerError, init_history_db


def test_all_application_modules_import_cleanly():
    modules = [
        "app",
        "config.settings",
        "models.architectures",
        "models.artifact_registry",
        "models.model_interface",
        "utils.analytics",
        "utils.batch_prediction",
        "utils.chemistry",
        "utils.health",
        "utils.history_manager",
        "utils.prediction",
        "utils.report_generator",
        "utils.ui_helpers",
        "views.about",
        "views.batch_prediction",
        "views.comparison",
        "views.history",
        "views.home",
        "views.prediction",
        "views.research_dashboard",
        "views.system_status",
    ]
    for mod in modules:
        imported = importlib.import_module(mod)
        assert imported is not None


def test_streamlit_config_requirements_and_readme():
    config_path = BASE_DIR / ".streamlit" / "config.toml"
    assert config_path.is_file()
    cfg = tomllib.loads(config_path.read_text(encoding="utf-8"))
    assert cfg["theme"]["primaryColor"] == "#1D4ED8"
    assert cfg["server"]["headless"] is True

    req_text = (BASE_DIR / "requirements.txt").read_text(encoding="utf-8")
    for pkg in ("streamlit", "torch", "rdkit", "pandas", "numpy", "scikit-learn", "joblib", "pennylane", "altair", "matplotlib", "pillow"):
        assert pkg in req_text
    assert "plotly" not in req_text

    readme_text = (BASE_DIR / "README.md").read_text(encoding="utf-8")
    for forbidden in ("sreev", "OneDrive", "C:\\"):
        assert forbidden not in readme_text
    for required_section in (
        "## 1. Project Overview",
        "## 2. Problem Statement",
        "## 5. Technology Stack",
        "## 7. Classical Model Architecture",
        "## 8. Quantum Model Architecture",
        "## 10. Installation",
        "## 14. Scientific Limitations",
        "## 15. Deployment Instructions",
    ):
        assert required_section in readme_text


def test_system_health_status_and_no_sensitive_paths(tmp_path):
    db_path = tmp_path / "health_check.db"
    rows = get_system_health_status(db_path=db_path, verify_engine_load=True)
    assert len(rows) == 7
    for row in rows:
        assert row["Status"] == "Ready"
        details = row["Details"]
        assert "C:\\" not in details
        assert "sreev" not in details
        assert "/Users/" not in details
        assert "/home/" not in details


def test_missing_checkpoint_and_readonly_db_fallbacks(tmp_path, monkeypatch):
    missing_path = tmp_path / "does_not_exist.pt"
    monkeypatch.setattr(prediction_mod, "CLASSICAL_CHECKPOINT_PATH", missing_path)
    prediction_mod._CACHED_ARTIFACTS = None

    bundle = prediction_mod.predict_admet("CCO")
    assert not bundle.success
    assert bundle.error_message
    assert "missing" in bundle.error_message.lower()
    assert "Traceback" not in bundle.error_message

    # Reset cache after monkeypatch check
    prediction_mod._CACHED_ARTIFACTS = None

    # Verify explicit invalid DB path raises clean HistoryManagerError
    blocker_file = tmp_path / "not_a_dir"
    blocker_file.write_text("x", encoding="utf-8")
    with pytest.raises(HistoryManagerError):
        init_history_db(blocker_file / "history.db")


def test_streamlit_full_navigation_clean_startup(tmp_path):
    from streamlit.testing.v1 import AppTest

    db_path = tmp_path / "nav_test.db"
    app_path = BASE_DIR / "app.py"
    at = AppTest.from_file(app_path)
    at.session_state["_history_db_path"] = db_path
    at.run(timeout=20)
    assert not at.exception

    for page_name in PAGES:
        at.sidebar.radio[0].set_value(page_name).run(timeout=20)
        assert not at.exception, f"Exception on page {page_name}: {at.exception}"
