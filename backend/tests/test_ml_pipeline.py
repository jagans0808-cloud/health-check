"""
Automated Pytest Suite: ML & Signal Processing Pipeline
-------------------------------------------------------
Verifies:
1. WAV file loading & format validation
2. Signal conditioning (resampling to 16 kHz & Butterworth 80-2000Hz bandpass)
3. Feature extraction (Strictly 36-D vector & matching FEATURE_NAMES)
4. Filename metadata parsing & clinical label mapping
5. Model artifact integrity & InferenceEngine loading
6. Sound pattern prediction & 45% confidence threshold
7. Poor-quality audio abstention
8. Corrupt / invalid audio handling
"""

import io
import json
from pathlib import Path
import numpy as np
import pytest
import soundfile as sf

from app.config import settings
from app.audio_processing import validate_audio, load_audio, assess_audio_quality, preprocess_audio
from app.feature_extraction import extract_features, FEATURE_NAMES
from app.inference import inference_engine
from ml.prepare_dataset import parse_filename_metadata, SOUND_LABEL_MAP


@pytest.fixture
def sample_synthetic_wav(tmp_path):
    """Generates a clean 4000 Hz synthetic audio signal with breath-like frequencies."""
    sr = 4000
    duration = 5.0
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    # Synthetic respiratory sound: base breath + wheeze harmonic (400 Hz)
    signal = 0.3 * np.sin(2 * np.pi * 150 * t) + 0.2 * np.sin(2 * np.pi * 400 * t)
    wav_path = tmp_path / "synthetic_sample.wav"
    sf.write(str(wav_path), signal.astype(np.float32), sr)
    return wav_path


@pytest.fixture
def sample_corrupt_file(tmp_path):
    """Creates a corrupted non-WAV file."""
    corrupt_path = tmp_path / "corrupt.wav"
    with open(corrupt_path, "wb") as f:
        f.write(b"NOT_A_VALID_RIFF_WAV_HEADER_DATA_1234567890")
    return corrupt_path


def test_wav_loading_and_validation(sample_synthetic_wav, sample_corrupt_file):
    """Verifies WAV file validation and loading."""
    # Valid file
    is_valid, err, meta = validate_audio(sample_synthetic_wav)
    assert is_valid is True
    assert err is None
    assert meta["sampling_rate"] == 4000
    assert meta["channels"] == 1
    assert meta["duration_seconds"] == pytest.approx(5.0, rel=0.05)

    # Corrupt file
    is_valid_corrupt, err_corrupt, _ = validate_audio(sample_corrupt_file)
    assert is_valid_corrupt is False
    assert err_corrupt is not None


def test_audio_preprocessing_resampling_and_bandpass(sample_synthetic_wav):
    """Verifies that preprocessing standardizes sample rate to 16 kHz and applies bandpass."""
    audio, sr, _ = load_audio(sample_synthetic_wav, target_sr=16000)
    assert sr == 16000
    assert len(audio) == 16000 * 5

    proc_audio, proc_sr = preprocess_audio(audio, sr, target_sr=16000, lowcut=80.0, highcut=2000.0)
    assert proc_sr == 16000
    assert len(proc_audio) == len(audio)
    assert not np.isnan(proc_audio).any()
    assert np.max(np.abs(proc_audio)) <= 0.95


def test_exactly_36_features_extracted():
    """Verifies feature dimension is exactly 36 and matches FEATURE_NAMES order."""
    assert len(FEATURE_NAMES) == 36

    # Test with 16 kHz signal
    sr = 16000
    sig = np.random.randn(sr * 3).astype(np.float32)
    feat_vec, feat_dict = extract_features(sig, sr=sr)

    assert isinstance(feat_vec, np.ndarray)
    assert feat_vec.shape == (36,)
    assert len(feat_dict) == 36
    assert list(feat_dict.keys()) == FEATURE_NAMES
    assert not np.isnan(feat_vec).any()


def test_filename_metadata_and_label_mapping():
    """Verifies parsing and ground truth label mappings from dataset filenames."""
    # Normal
    res_normal = parse_filename_metadata("BP100_N,N,P R M,70,F.wav")
    assert res_normal["is_valid_format"] is True
    assert res_normal["patient_id"] == "BP100"
    assert res_normal["disease"] == "N"
    assert res_normal["target_label"] == "normal"
    assert res_normal["is_trainable"] is True
    assert res_normal["sex"] == "F"
    assert res_normal["age"] == 70

    # Wheezes (E W and I E W)
    res_ew = parse_filename_metadata("BP10_Asthma,E W,P R U,59,M.wav")
    assert res_ew["target_label"] == "wheezes"
    assert res_ew["is_trainable"] is True

    res_iew = parse_filename_metadata("BP1_Asthma,I E W,P L L,70,M.wav")
    assert res_iew["target_label"] == "wheezes"

    # Crackles (Crep, C, I C)
    res_crep = parse_filename_metadata("BP105_Lung Fibrosis,Crep,A U R,44,M.wav")
    assert res_crep["target_label"] == "crackles"

    res_c = parse_filename_metadata("BP11_Heart Failure,C,P L L,53,M.wav")
    assert res_c["target_label"] == "crackles"

    # Combined
    res_comb = parse_filename_metadata("BP45_COPD,I C E W,P L L,65,M.wav")
    assert res_comb["target_label"] == "combined_crackles_wheezes"
    assert res_comb["is_trainable"] is True

    # Ambiguous / Unsupported (Must be flagged as review, not trained)
    res_bronch = parse_filename_metadata("BP88_Pneumonia,Bronchial,P R L,50,F.wav")
    assert res_bronch["target_label"] == "review"
    assert res_bronch["is_trainable"] is False

    res_icb = parse_filename_metadata("BP92_COPD,I C B,P L M,62,M.wav")
    assert res_icb["target_label"] == "review"
    assert res_icb["is_trainable"] is False


def test_model_loading_and_inference_engine():
    """Verifies that the trained Random Forest model is active and loaded."""
    inference_engine.reload()
    assert inference_engine.is_loaded is True
    assert inference_engine.model is not None
    assert inference_engine.scaler is not None
    assert len(inference_engine.classes) == 4
    assert "RF" in inference_engine.model_version


def test_prediction_output_and_confidence_threshold():
    """Verifies model prediction, probabilities, and 45% confidence threshold."""
    inference_engine.reload()

    # Generate synthetic breath signal
    sr = 16000
    t = np.linspace(0, 4.0, sr * 4, endpoint=False)
    synthetic_signal = 0.4 * np.sin(2 * np.pi * 350 * t) + 0.1 * np.random.randn(len(t))

    result = inference_engine.predict(synthetic_signal.astype(np.float32), sr=sr, quality_status="acceptable")

    assert result["available"] is True
    assert result["predicted_category"] in inference_engine.classes
    assert 0.0 <= result["confidence_score"] <= 1.0
    assert len(result["class_probabilities"]) == 4

    # Confidence threshold rule: if confidence < 0.45, is_uncertain must be True
    if result["confidence_score"] < 0.45:
        assert result["is_uncertain"] is True
        assert "Low model confidence" in result["uncertainty_reason"]


def test_poor_quality_audio_triggers_uncertainty():
    """Verifies that poor or silent audio quality triggers uncertainty flags."""
    inference_engine.reload()

    sr = 16000
    almost_silent_signal = 1e-5 * np.random.randn(sr * 4).astype(np.float32)

    result = inference_engine.predict(almost_silent_signal, sr=sr, quality_status="poor")
    assert result["is_uncertain"] is True
    assert result["review_priority"] in ["attention", "uncertain"]

