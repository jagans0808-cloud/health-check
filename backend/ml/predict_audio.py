"""
Smart Lung Mapping System - Standalone CLI Prediction Tool
----------------------------------------------------------
Allows testing audio file prediction directly from the terminal.

Usage:
    python ml/predict_audio.py path/to/sample.wav
"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.audio_processing import validate_audio, load_audio, assess_audio_quality, preprocess_audio
from app.inference import inference_engine

def predict_single_file(audio_path: str):
    p = Path(audio_path)
    print(f"\n--- Analyzing Audio File: {p.name} ---")

    # 1. Validation
    is_valid, err, meta = validate_audio(p)
    if not is_valid:
        print(f"[Validation Error]: {err}")
        return

    print(f"Sampling Rate: {meta['sampling_rate']} Hz | Duration: {meta['duration_seconds']}s | Channels: {meta['channels']}")

    # 2. Quality
    audio_data, sr, _ = load_audio(p)
    quality = assess_audio_quality(audio_data, sr)
    print(f"Audio Quality Status: {quality['quality_status'].upper()} (SNR: {quality['snr_db']} dB, RMS: {quality['rms_energy']:.6f})")
    if quality["warnings"]:
        for w in quality["warnings"]:
            print(f"  [Warning]: {w}")

    # 3. Preprocess
    proc_audio, proc_sr = preprocess_audio(audio_data, sr, target_sr=16000)

    # 4. Infer
    result = inference_engine.predict(proc_audio, sr=proc_sr, quality_status=quality["quality_status"])
    print("\n--- Model Inference Output ---")
    if not result["available"]:
        print(f"Status: {result['uncertainty_reason']}")
        return

    print(f"Predicted Pattern:  {result['predicted_category'].upper()}")
    print(f"Confidence Score:   {result['confidence_score']*100:.2f}% (Uncalibrated)")
    print(f"Review Priority:    {result['review_priority'].upper()}")
    print(f"Model Version:      {result['model_version']}")
    if result["is_uncertain"]:
        print(f"Uncertainty Reason: {result['uncertainty_reason']}")
    print("\nClass Probabilities:")
    for cls, prob in result["class_probabilities"].items():
        print(f"  - {cls:<25}: {prob*100:6.2f}%")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python ml/predict_audio.py <path_to_wav_file>")
        sys.exit(1)
    predict_single_file(sys.argv[1])

