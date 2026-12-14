import io
import os
import sys
import shutil
import tempfile
from pathlib import Path
from datetime import datetime

# Ensure backend root is on Python path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from app.main import app
from app.config import settings
from app.database import Base, engine, SessionLocal, get_db
from app.audio_processing import (
    validate_audio, load_audio, assess_audio_quality,
    preprocess_audio, generate_waveform_data, generate_spectrogram_image
)
from app.feature_extraction import extract_features, get_feature_names
from app.lung_mapping import build_session_lung_map, compare_bilateral_zones, resolve_zone_color
from app.report_generator import generate_session_pdf_report
from app.inference import ModelInferenceEngine
from app.models import Patient, RecordingSession, AudioRecording, AnalysisResult

client = TestClient(app)


@pytest.fixture(scope="session", autouse=True)
def setup_test_environment():
    """Initializes tables for test runs."""
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def sample_wav_path(tmp_path):
    """Generates a valid 3-second synthetic respiratory WAV file."""
    sr = 16000
    duration = 3.0
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    # Sine wave + small gaussian noise simulating vesicular breathing
    signal = 0.3 * np.sin(2 * np.pi * 300 * t) + 0.05 * np.random.randn(len(t))
    file_path = tmp_path / "test_breath.wav"
    sf.write(str(file_path), signal.astype(np.float32), sr)
    return file_path


def test_health_endpoint():
    """Verifies that the /api/health endpoint returns healthy status."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "active_model_loaded" in data


def test_patient_crud():
    """Tests creating and fetching an anonymous patient record."""
    pid = f"PAT-TEST-{datetime.utcnow().strftime('%f')}"
    # 1. Create patient
    res = client.post("/api/patients", json={"patient_id": pid, "notes": "Test patient"})
    assert res.status_code == 201
    assert res.json()["patient_id"] == pid

    # 2. Duplicate prevention
    res_dup = client.post("/api/patients", json={"patient_id": pid})
    assert res_dup.status_code == 409

    # 3. Retrieve patient
    res_get = client.get(f"/api/patients/{pid}")
    assert res_get.status_code == 200
    assert res_get.json()["patient_id"] == pid


def test_session_creation():
    """Tests session creation linked to a patient."""
    pid = f"PAT-TEST-{datetime.utcnow().strftime('%f')}"
    client.post("/api/patients", json={"patient_id": pid})

    res = client.post("/api/sessions", json={"patient_id": pid, "notes": "Initial session"})
    assert res.status_code == 201
    session_data = res.json()
    assert "session_id" in session_data
    assert session_data["patient_id"] == pid


def test_audio_validation(sample_wav_path, tmp_path):
    """Tests audio format validation and rejection of invalid files."""
    # 1. Valid WAV
    is_valid, err, meta = validate_audio(sample_wav_path)
    assert is_valid is True
    assert err is None
    assert meta["sampling_rate"] == 16000
    assert meta["duration_seconds"] >= 2.0

    # 2. Too short audio
    short_file = tmp_path / "short.wav"
    sf.write(str(short_file), np.zeros(1000, dtype=np.float32), 16000)
    is_valid, err, _ = validate_audio(short_file)
    assert is_valid is False
    assert "too short" in err.lower()

    # 3. Corrupt/Empty file
    empty_file = tmp_path / "empty.wav"
    empty_file.touch()
    is_valid, err, _ = validate_audio(empty_file)
    assert is_valid is False
    assert "empty" in err.lower()


def test_audio_preprocessing_and_features(sample_wav_path):
    """Tests bandpass filtering and acoustic feature extraction."""
    audio, sr, _ = load_audio(sample_wav_path)
    proc_audio, proc_sr = preprocess_audio(audio, sr, target_sr=16000)
    
    assert proc_sr == 16000
    assert len(proc_audio) == len(audio)
    assert np.max(np.abs(proc_audio)) <= 0.95

    # Feature extraction
    feat_vec, feat_dict = extract_features(proc_audio, sr=proc_sr)
    assert feat_vec.shape[0] == 36
    assert len(feat_dict) == 36
    assert "spectral_centroid_mean" in feat_dict
    assert "mfcc_1_mean" in feat_dict


def test_lung_mapping_logic():
    """Tests anatomical zone mapping and bilateral symmetry evaluation."""
    zones = [
        {"location_id": "left_upper_anterior", "name": "LUA", "side": "left", "view": "anterior", "zone": "upper", "has_recording": True, "predicted_category": "normal"},
        {"location_id": "right_upper_anterior", "name": "RUA", "side": "right", "view": "anterior", "zone": "upper", "has_recording": True, "predicted_category": "normal"},
        {"location_id": "left_lower_anterior", "name": "LLA", "side": "left", "view": "anterior", "zone": "lower", "has_recording": True, "predicted_category": "crackles"},
        {"location_id": "right_lower_anterior", "name": "RLA", "side": "right", "view": "anterior", "zone": "lower", "has_recording": True, "predicted_category": "normal"},
    ]
    comparisons = compare_bilateral_zones(zones)
    
    # Upper Anterior should be symmetric
    ua = next(c for c in comparisons if c["zone_name"] == "Upper Anterior")
    assert ua["is_symmetric"] is True

    # Lower Anterior should be asymmetric
    la = next(c for c in comparisons if c["zone_name"] == "Lower Anterior")
    assert la["is_symmetric"] is False


def test_pdf_report_generation(tmp_path):
    """Tests PDF report generator compilation."""
    pdf_out = tmp_path / "test_report.pdf"
    zones = [
        {"location_id": "left_upper_anterior", "name": "Left Upper Anterior", "side": "left", "view": "anterior", "has_recording": True, "quality_status": "acceptable", "predicted_category": "normal", "confidence_score": 0.91, "review_priority": "normal"}
    ]
    comps = [
        {"zone_name": "Upper Anterior", "view": "Anterior", "is_symmetric": True, "comparison_notes": "Symmetric acoustic pattern"}
    ]
    res_path = generate_session_pdf_report(
        session_id="SES-TEST-001",
        patient_id="PAT-TEST-001",
        session_date=datetime.utcnow(),
        lung_map_zones=zones,
        bilateral_comparisons=comps,
        model_version="RF-TEST-v1",
        spectrogram_paths={},
        output_pdf_path=pdf_out
    )
    assert res_path.exists()
    assert res_path.stat().st_size > 1000
