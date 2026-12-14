from pathlib import Path
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc

from ..config import settings
from ..database import get_db
from ..models import Patient, RecordingSession, AudioRecording, AnalysisResult
from ..schemas import ReportGenerationResponse, DashboardStatsResponse
from ..lung_mapping import build_session_lung_map, compare_bilateral_zones
from ..report_generator import generate_session_pdf_report
from ..inference import inference_engine

router = APIRouter(prefix="", tags=["Reports & Dashboard"])


@router.get("/reports/{session_id}")
def download_session_report(session_id: str, db: Session = Depends(get_db)):
    """
    Compiles and downloads a multi-page PDF auscultation screening report for a session.
    """
    session = db.query(RecordingSession).filter(RecordingSession.session_id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")

    recordings = db.query(AudioRecording).filter(AudioRecording.session_id == session_id).all()
    rec_by_location = {r.recording_location: r for r in recordings}

    # Build anatomical zones and bilateral pairs
    map_data = build_session_lung_map(session_id, session.patient_id, rec_by_location)
    comparisons = compare_bilateral_zones(map_data["zones"])

    # Collect spectrogram images
    spectrogram_paths = {}
    for r in recordings:
        if r.analysis and r.analysis.spectrogram_image_path:
            p = Path(r.analysis.spectrogram_image_path)
            if p.exists():
                spectrogram_paths[r.recording_location] = p

    report_filename = f"LungReport_{session.patient_id}_{session_id}.pdf"
    output_pdf_path = settings.REPORTS_DIR / report_filename

    try:
        generate_session_pdf_report(
            session_id=session.session_id,
            patient_id=session.patient_id,
            session_date=session.created_at,
            lung_map_zones=map_data["zones"],
            bilateral_comparisons=comparisons,
            model_version=inference_engine.model_version,
            spectrogram_paths=spectrogram_paths,
            output_pdf_path=output_pdf_path
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")

    return FileResponse(
        path=str(output_pdf_path),
        filename=report_filename,
        media_type="application/pdf"
    )


@router.get("/dashboard/stats", response_model=DashboardStatsResponse)
def get_dashboard_statistics(db: Session = Depends(get_db)):
    """
    Aggregates live database statistics for the main dashboard.
    Strictly queries SQLite to ensure no hardcoded or fabricated statistics.
    """
    total_patients = db.query(Patient).count()
    total_sessions = db.query(RecordingSession).count()
    total_recordings = db.query(AudioRecording).count()
    analyzed_recordings = db.query(AnalysisResult).count()
    
    # Needs review: flagged, attention, high_priority, or poor quality
    needing_review = (
        db.query(AnalysisResult)
        .filter(
            (AnalysisResult.review_priority.in_(["attention", "high_priority", "uncertain"])) |
            (AnalysisResult.review_status == "flagged") |
            (AnalysisResult.is_uncertain == True)
        )
        .count()
    )

    # Recent recordings activity (last 6)
    recent_records = (
        db.query(AudioRecording)
        .order_by(desc(AudioRecording.created_at))
        .limit(6)
        .all()
    )

    recent_activity = []
    for r in recent_records:
        recent_activity.append({
            "recording_id": r.recording_id,
            "patient_id": r.patient_id,
            "session_id": r.session_id,
            "location": r.recording_location,
            "quality": r.quality_status,
            "predicted": r.analysis.predicted_category if r.analysis else "Unanalyzed",
            "priority": r.analysis.review_priority if r.analysis else "None",
            "timestamp": r.created_at.isoformat()
        })

    return DashboardStatsResponse(
        total_patients=total_patients,
        total_sessions=total_sessions,
        total_recordings=total_recordings,
        analyzed_recordings=analyzed_recordings,
        recordings_needing_review=needing_review,
        active_model_version=inference_engine.model_version if inference_engine.is_loaded else None,
        recent_activity=recent_activity
    )

