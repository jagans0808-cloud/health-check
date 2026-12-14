import json
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import AudioRecording, AnalysisResult, RecordingSession
from ..schemas import (
    AnalysisResultResponse, AudioAnalysisDetailResponse,
    AudioQualityInfo, WaveformData, LungMapResponse, BilateralComparisonResponse
)
from ..audio_processing import (
    load_audio, assess_audio_quality, preprocess_audio,
    generate_waveform_data, generate_spectrogram_image
)
from ..inference import inference_engine
from ..lung_mapping import build_session_lung_map, compare_bilateral_zones

router = APIRouter(prefix="", tags=["Analysis & Lung Mapping"])


@router.post("/analysis/{recording_id}", response_model=AnalysisResultResponse, status_code=status.HTTP_200_OK)
def run_audio_analysis(recording_id: str, db: Session = Depends(get_db)):
    """
    Executes full signal processing, acoustic feature extraction, and ML inference
    for a specific audio recording.
    """
    rec = db.query(AudioRecording).filter(AudioRecording.recording_id == recording_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail=f"Recording '{recording_id}' not found.")

    raw_path = Path(rec.file_path)
    if not raw_path.exists():
        raise HTTPException(status_code=404, detail="Audio file not found on disk.")

    # 1. Load raw audio
    raw_audio, sr, _ = load_audio(raw_path)

    # 2. Re-assess quality
    quality = assess_audio_quality(raw_audio, sr)
    rec.quality_status = quality["quality_status"]
    rec.quality_notes = "; ".join(quality["warnings"]) if quality["warnings"] else "Acceptable signal quality"

    # 3. Preprocess audio (Bandpass filter 80-2000 Hz, peak normalize)
    proc_audio, proc_sr = preprocess_audio(raw_audio, sr, target_sr=settings.TARGET_SAMPLING_RATE)

    # 4. Generate & save Spectrogram Image
    spec_path = settings.PROCESSED_DIR / f"{recording_id}_spectrogram.png"
    try:
        generate_spectrogram_image(proc_audio, proc_sr, spec_path)
    except Exception as e:
        print(f"[Analysis] Error generating spectrogram: {e}")

    # 5. Generate Waveform Data
    waveform_data = generate_waveform_data(proc_audio, proc_sr, max_points=1200)
    waveform_json_path = settings.PROCESSED_DIR / f"{recording_id}_waveform.json"
    try:
        with open(waveform_json_path, "w", encoding="utf-8") as wf:
            json.dump(waveform_data, wf)
    except Exception as e:
        print(f"[Analysis] Error writing waveform json: {e}")

    # 6. ML Inference
    prediction = inference_engine.predict(
        proc_audio,
        sr=proc_sr,
        quality_status=rec.quality_status
    )

    # 7. Persist or update AnalysisResult
    analysis = db.query(AnalysisResult).filter(AnalysisResult.recording_id == recording_id).first()
    if not analysis:
        analysis = AnalysisResult(recording_id=recording_id)
        db.add(analysis)

    analysis.predicted_category = prediction["predicted_category"]
    analysis.confidence_score = prediction["confidence_score"]
    analysis.class_probabilities = json.dumps(prediction["class_probabilities"]) if prediction["class_probabilities"] else None
    analysis.features_json = json.dumps(prediction["features"]) if prediction["features"] else None
    analysis.review_priority = prediction["review_priority"]
    analysis.review_status = "flagged" if prediction["review_priority"] in ["attention", "high_priority"] else "unreviewed"
    analysis.is_uncertain = prediction["is_uncertain"]
    analysis.uncertainty_reason = prediction["uncertainty_reason"]
    analysis.model_version = prediction["model_version"]
    analysis.waveform_data_path = str(waveform_json_path)
    analysis.spectrogram_image_path = str(spec_path)

    db.commit()
    db.refresh(analysis)

    return AnalysisResultResponse(
        id=analysis.id,
        recording_id=analysis.recording_id,
        predicted_category=analysis.predicted_category,
        confidence_score=analysis.confidence_score,
        class_probabilities=json.loads(analysis.class_probabilities) if analysis.class_probabilities else None,
        features=json.loads(analysis.features_json) if analysis.features_json else None,
        review_priority=analysis.review_priority,
        review_status=analysis.review_status,
        is_uncertain=analysis.is_uncertain,
        uncertainty_reason=analysis.uncertainty_reason,
        model_version=analysis.model_version,
        waveform_url=f"/api/analysis/{recording_id}/waveform",
        spectrogram_url=f"/api/analysis/{recording_id}/spectrogram",
        analyzed_at=analysis.analyzed_at
    )


@router.get("/analysis/{recording_id}", response_model=AudioAnalysisDetailResponse)
def get_analysis_detail(recording_id: str, db: Session = Depends(get_db)):
    """Retrieves full analysis, waveform points, spectrogram link, and audio quality details."""
    rec = db.query(AudioRecording).filter(AudioRecording.recording_id == recording_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail=f"Recording '{recording_id}' not found.")

    analysis = rec.analysis

    # Reconstruct or read waveform
    wf_data = None
    if analysis and analysis.waveform_data_path and Path(analysis.waveform_data_path).exists():
        try:
            with open(analysis.waveform_data_path, "r", encoding="utf-8") as f:
                wf_dict = json.load(f)
                wf_data = WaveformData(
                    times=wf_dict["times"],
                    amplitudes=wf_dict["amplitudes"],
                    sampling_rate=wf_dict["sampling_rate"],
                    duration_seconds=wf_dict["duration_seconds"]
                )
        except Exception:
            pass

    # Fallback to computing waveform on the fly if analysis exists without saved json
    if wf_data is None:
        try:
            audio_data, sr, _ = load_audio(Path(rec.file_path))
            wf_dict = generate_waveform_data(audio_data, sr)
            wf_data = WaveformData(
                times=wf_dict["times"],
                amplitudes=wf_dict["amplitudes"],
                sampling_rate=wf_dict["sampling_rate"],
                duration_seconds=wf_dict["duration_seconds"]
            )
        except Exception:
            wf_data = None

    quality_info = AudioQualityInfo(
        quality_status=rec.quality_status,
        duration_seconds=rec.duration_seconds,
        sampling_rate=rec.sampling_rate,
        warnings=[w.strip() for w in (rec.quality_notes or "").split(";") if w.strip()]
    )

    analysis_resp = None
    if analysis:
        analysis_resp = AnalysisResultResponse(
            id=analysis.id,
            recording_id=analysis.recording_id,
            predicted_category=analysis.predicted_category,
            confidence_score=analysis.confidence_score,
            class_probabilities=json.loads(analysis.class_probabilities) if analysis.class_probabilities else None,
            features=json.loads(analysis.features_json) if analysis.features_json else None,
            review_priority=analysis.review_priority,
            review_status=analysis.review_status,
            is_uncertain=analysis.is_uncertain,
            uncertainty_reason=analysis.uncertainty_reason,
            model_version=analysis.model_version,
            waveform_url=f"/api/analysis/{recording_id}/waveform",
            spectrogram_url=f"/api/analysis/{recording_id}/spectrogram",
            analyzed_at=analysis.analyzed_at
        )

    return AudioAnalysisDetailResponse(
        recording=rec,
        quality=quality_info,
        analysis=analysis_resp,
        waveform=wf_data,
        spectrogram_url=f"/api/analysis/{recording_id}/spectrogram" if (analysis and analysis.spectrogram_image_path) else None,
        audio_stream_url=f"/api/recordings/{recording_id}/stream"
    )


@router.get("/analysis/{recording_id}/spectrogram")
def get_spectrogram_image_file(recording_id: str, db: Session = Depends(get_db)):
    """Serves the generated spectrogram PNG image."""
    analysis = db.query(AnalysisResult).filter(AnalysisResult.recording_id == recording_id).first()
    if not analysis or not analysis.spectrogram_image_path:
        raise HTTPException(status_code=404, detail="Spectrogram has not been generated for this recording.")

    p = Path(analysis.spectrogram_image_path)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Spectrogram image file not found on server.")

    return FileResponse(path=str(p), media_type="image/png")


@router.get("/sessions/{session_id}/lung-map", response_model=LungMapResponse)
def get_session_lung_map(session_id: str, db: Session = Depends(get_db)):
    """Retrieves spatial anatomical lung map and auscultation findings across all 8 zones."""
    session = db.query(RecordingSession).filter(RecordingSession.session_id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    recordings = db.query(AudioRecording).filter(AudioRecording.session_id == session_id).all()
    rec_by_location = {r.recording_location: r for r in recordings}

    map_result = build_session_lung_map(session_id, session.patient_id, rec_by_location)
    return LungMapResponse(**map_result)


@router.get("/sessions/{session_id}/bilateral-comparison", response_model=BilateralComparisonResponse)
def get_bilateral_comparison(session_id: str, db: Session = Depends(get_db)):
    """Computes symmetry comparisons between corresponding left and right lung zones."""
    session = db.query(RecordingSession).filter(RecordingSession.session_id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    recordings = db.query(AudioRecording).filter(AudioRecording.session_id == session_id).all()
    rec_by_location = {r.recording_location: r for r in recordings}

    map_result = build_session_lung_map(session_id, session.patient_id, rec_by_location)
    comparisons = compare_bilateral_zones(map_result["zones"])

    # Determine brief summary
    asym_count = sum(1 for c in comparisons if c["is_symmetric"] is False)
    sym_count = sum(1 for c in comparisons if c["is_symmetric"] is True)
    
    if asym_count > 0:
        summary = f"Detected {asym_count} contralateral acoustic asymmetry zone(s). Further auscultation review recommended."
    elif sym_count > 0:
        summary = f"Observed acoustic symmetry across {sym_count} recorded contralateral paired location(s)."
    else:
        summary = "Insufficient recorded bilateral pairs to evaluate contralateral symmetry."

    return BilateralComparisonResponse(
        session_id=session_id,
        patient_id=session.patient_id,
        pairs=comparisons,
        summary=summary,
        disclaimer="Differences between bilateral sounds indicate acoustic variation and require clinical review. Do not interpret as a disease diagnosis."
    )

