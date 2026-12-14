"""
Smart Lung Mapping System - Sample Output Generator
---------------------------------------------------
Populates a complete, realistic clinical demonstration session:
- Anonymous Patient: PAT-DEMO-2024
- Session: SES-DEMO-001
- 8 Anatomical Auscultation Recordings across Anterior & Posterior views
- Signal filtering (80-2000 Hz Butterworth bandpass)
- Mel-spectrogram PNG generations (50-2000 Hz)
- 36-D Acoustic feature extractions
- Trained Random Forest ML classifications
- Bilateral symmetry evaluations
- Formal ReportLab PDF screening report export
"""

import sys
import json
import uuid
from pathlib import Path
from datetime import datetime

import numpy as np
import soundfile as sf

BACKEND_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.database import SessionLocal, init_db
from app.models import Patient, RecordingSession, AudioRecording, AnalysisResult
from app.audio_processing import (
    load_audio, assess_audio_quality, preprocess_audio,
    generate_waveform_data, generate_spectrogram_image
)
from app.inference import inference_engine
from app.lung_mapping import build_session_lung_map, compare_bilateral_zones
from app.report_generator import generate_session_pdf_report


def generate_synthesized_sound(sound_type: str, duration: float = 4.0, sr: int = 16000) -> np.ndarray:
    """Generates physically modeled auscultation waveforms."""
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    # Respiratory envelope: 2 breath cycles in 4 seconds
    cycle_env = (np.sin(np.pi * t / 2.0) ** 2)
    # Colored respiratory breath sound (100 - 500 Hz low-pass proxy)
    base_breath = np.random.randn(len(t)) * 0.22 * cycle_env

    if sound_type == "normal":
        return base_breath.astype(np.float32)

    elif sound_type == "wheezes":
        # Continuous musical tones (480 Hz fundamental, 960 Hz harmonic)
        f1, f2 = 480.0, 960.0
        wheeze_tones = (
            np.sin(2 * np.pi * f1 * t) * 0.42 +
            np.sin(2 * np.pi * f2 * t) * 0.20
        ) * cycle_env
        return (base_breath * 0.35 + wheeze_tones).astype(np.float32)

    elif sound_type == "crackles":
        # Explosive discontinuous click transients
        crackle_wave = base_breath.copy()
        num_clicks = 18
        click_locs = np.random.randint(int(0.15 * len(t)), int(0.85 * len(t)), size=num_clicks)
        for loc in click_locs:
            click_len = int(0.012 * sr)  # 12 ms
            if loc + click_len < len(t):
                d = np.exp(-np.linspace(0, 6, click_len))
                osc = np.sin(2 * np.pi * 1250 * np.linspace(0, 0.012, click_len))
                crackle_wave[loc:loc+click_len] += osc * d * 0.85
        return crackle_wave.astype(np.float32)

    elif sound_type == "combined":
        # Both musical wheezing and explosive crackles
        wheeze_component = np.sin(2 * np.pi * 520 * t) * cycle_env * 0.35
        combined_wave = base_breath * 0.30 + wheeze_component
        click_locs = np.random.randint(int(0.15 * len(t)), int(0.85 * len(t)), size=14)
        for loc in click_locs:
            click_len = int(0.012 * sr)
            if loc + click_len < len(t):
                d = np.exp(-np.linspace(0, 6, click_len))
                osc = np.sin(2 * np.pi * 1100 * np.linspace(0, 0.012, click_len))
                combined_wave[loc:loc+click_len] += osc * d * 0.75
        return combined_wave.astype(np.float32)

    return base_breath.astype(np.float32)


def populate_sample_dataset():
    print("=" * 65)
    print("PRODUCING COMPLETE SAMPLE OUTPUTS FOR SMART LUNG MAPPING SYSTEM")
    print("=" * 65)

    init_db()
    inference_engine.reload()
    db = SessionLocal()

    patient_id = "PAT-DEMO-2024"
    session_id = "SES-DEMO-001"

    # 1. Create or retrieve Patient
    patient = db.query(Patient).filter(Patient.patient_id == patient_id).first()
    if not patient:
        patient = Patient(
            patient_id=patient_id,
            notes="Biomedical engineering student demonstration subject. Baseline auscultation evaluation."
        )
        db.add(patient)
        db.commit()
        db.refresh(patient)
        print(f"[1/6] Created Sample Patient: {patient_id}")
    else:
        print(f"[1/6] Using Existing Patient: {patient_id}")

    # 2. Create or retrieve Session
    session = db.query(RecordingSession).filter(RecordingSession.session_id == session_id).first()
    if not session:
        session = RecordingSession(
            session_id=session_id,
            patient_id=patient_id,
            notes="Complete 8-zone bilateral thoracic auscultation protocol."
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        print(f"[2/6] Created Sample Session: {session_id}")
    else:
        print(f"[2/6] Using Existing Session: {session_id}")

    # 3. Setup 8 Anatomical Locations and Sound Types
    locations_setup = [
        {"loc": "left_upper_anterior",  "type": "normal",   "name": "Left Upper Anterior (LUA)"},
        {"loc": "right_upper_anterior", "type": "wheezes",  "name": "Right Upper Anterior (RUA)"},
        {"loc": "left_lower_anterior",  "type": "crackles", "name": "Left Lower Anterior (LLA)"},
        {"loc": "right_lower_anterior", "type": "combined", "name": "Right Lower Anterior (RLA)"},
        {"loc": "left_upper_posterior", "type": "normal",   "name": "Left Upper Posterior (LUP)"},
        {"loc": "right_upper_posterior","type": "wheezes",  "name": "Right Upper Posterior (RUP)"},
        {"loc": "left_lower_posterior", "type": "crackles", "name": "Left Lower Posterior (LLP)"},
        {"loc": "right_lower_posterior","type": "normal",   "name": "Right Lower Posterior (RLP)"},
    ]

    print("\n[3/6] Generating and processing 8 location recordings...")
    recordings_map = {}
    spectrogram_paths = {}

    for item in locations_setup:
        loc_id = item["loc"]
        sound_type = item["type"]
        loc_name = item["name"]

        # Generate audio
        audio_raw = generate_synthesized_sound(sound_type, duration=4.0, sr=16000)
        rec_uuid = uuid.uuid4().hex[:8].upper()
        rec_id = f"REC-DEMO-{rec_uuid}"
        
        # Save raw WAV file
        wav_filename = f"{session_id}_{loc_id}_{rec_uuid}.wav"
        wav_path = settings.UPLOAD_DIR / wav_filename
        sf.write(str(wav_path), audio_raw, 16000)

        # Quality assessment
        quality = assess_audio_quality(audio_raw, 16000)

        # Preprocess (80-2000 Hz Butterworth filter)
        audio_proc, proc_sr = preprocess_audio(audio_raw, 16000, target_sr=16000)

        # Save Spectrogram Image (PNG)
        spec_path = settings.PROCESSED_DIR / f"{rec_id}_spectrogram.png"
        generate_spectrogram_image(audio_proc, proc_sr, spec_path)
        spectrogram_paths[loc_id] = spec_path

        # Save Waveform JSON
        wf_data = generate_waveform_data(audio_proc, proc_sr, max_points=1000)
        wf_path = settings.PROCESSED_DIR / f"{rec_id}_waveform.json"
        with open(wf_path, "w", encoding="utf-8") as f:
            json.dump(wf_data, f)

        # Run Machine Learning Inference
        pred = inference_engine.predict(audio_proc, sr=proc_sr, quality_status=quality["quality_status"])

        # Delete existing recording at this location in this session if any
        existing_rec = db.query(AudioRecording).filter(
            AudioRecording.session_id == session_id,
            AudioRecording.recording_location == loc_id
        ).first()
        if existing_rec:
            db.delete(existing_rec)
            db.commit()

        # Insert AudioRecording
        rec = AudioRecording(
            recording_id=rec_id,
            session_id=session_id,
            patient_id=patient_id,
            recording_location=loc_id,
            file_path=str(wav_path),
            original_filename=f"{loc_id}_{sound_type}.wav",
            file_size_bytes=wav_path.stat().st_size,
            sampling_rate=16000,
            duration_seconds=4.0,
            channels=1,
            quality_status=quality["quality_status"],
            quality_notes="; ".join(quality["warnings"]) if quality["warnings"] else "Acceptable signal quality"
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)

        # Insert AnalysisResult
        analysis = AnalysisResult(
            recording_id=rec_id,
            predicted_category=pred["predicted_category"],
            confidence_score=pred["confidence_score"],
            class_probabilities=json.dumps(pred["class_probabilities"]) if pred["class_probabilities"] else None,
            features_json=json.dumps(pred["features"]) if pred["features"] else None,
            review_priority=pred["review_priority"],
            review_status="flagged" if pred["review_priority"] in ["attention", "high_priority"] else "unreviewed",
            is_uncertain=pred["is_uncertain"],
            uncertainty_reason=pred["uncertainty_reason"],
            model_version=pred["model_version"],
            waveform_data_path=str(wf_path),
            spectrogram_image_path=str(spec_path)
        )
        db.add(analysis)
        db.commit()

        recordings_map[loc_id] = rec
        score_pct = f"{pred['confidence_score']*100:.1f}%" if pred['confidence_score'] else 'N/A'
        print(f"  -> {loc_name:<32} | {pred['predicted_category'].upper():<12} | Conf: {score_pct:<7} | Flag: {pred['review_priority']}")

    # 4. Generate Lung Map & Bilateral Comparisons
    print("\n[4/6] Evaluating anatomical zones and bilateral contralateral pairs...")
    lung_map_data = build_session_lung_map(session_id, patient_id, recordings_map)
    bilateral_comps = compare_bilateral_zones(lung_map_data["zones"])

    for comp in bilateral_comps:
        sym_str = "SYMMETRIC" if comp["is_symmetric"] is True else "ASYMMETRIC" if comp["is_symmetric"] is False else "INCOMPLETE"
        print(f"  * Pair: {comp['zone_name']:<18} ({comp['view']}) -> {sym_str:<12} | {comp['comparison_notes']}")

    # 5. Compile Formal PDF Screening Report
    print("\n[5/6] Compiling formal PDF screening report using ReportLab...")
    report_filename = f"Sample_Report_{patient_id}_{session_id}.pdf"
    output_pdf_path = settings.REPORTS_DIR / report_filename

    generate_session_pdf_report(
        session_id=session_id,
        patient_id=patient_id,
        session_date=session.created_at,
        lung_map_zones=lung_map_data["zones"],
        bilateral_comparisons=bilateral_comps,
        model_version=inference_engine.model_version,
        spectrogram_paths=spectrogram_paths,
        output_pdf_path=output_pdf_path
    )
    print(f"  -> PDF Report successfully generated: {output_pdf_path}")
    print(f"  -> Report file size: {output_pdf_path.stat().st_size / 1024:.1f} KB")

    db.close()

    print("\n" + "=" * 65)
    print("SUCCESS: SAMPLE OUTPUT GENERATION COMPLETE!")
    print(f"1. Patient ID:   {patient_id}")
    print(f"2. Session ID:   {session_id}")
    print(f"3. PDF Report:   {output_pdf_path}")
    print("4. Browser View: Refresh http://localhost:5173 to see the complete lung map!")
    print("=" * 65)


if __name__ == "__main__":
    populate_sample_dataset()

