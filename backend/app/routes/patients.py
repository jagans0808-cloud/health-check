from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import desc

from ..database import get_db
from ..models import Patient, RecordingSession, AudioRecording, AnalysisResult
from ..schemas import (
    PatientCreate, PatientResponse,
    SessionCreate, SessionResponse,
    AudioRecordingResponse
)

router = APIRouter(prefix="", tags=["Patients & Sessions"])


@router.get("/patients", response_model=List[PatientResponse])
def list_patients(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Retrieves paginated list of registered anonymous patients."""
    query = db.query(Patient)
    if search:
        query = query.filter(Patient.patient_id.ilike(f"%{search}%"))
    
    patients = query.order_by(desc(Patient.created_at)).offset(skip).limit(limit).all()
    
    # Compute counts
    response = []
    for p in patients:
        session_count = db.query(RecordingSession).filter(RecordingSession.patient_id == p.patient_id).count()
        rec_count = db.query(AudioRecording).filter(AudioRecording.patient_id == p.patient_id).count()
        response.append(
            PatientResponse(
                id=p.id,
                patient_id=p.patient_id,
                notes=p.notes,
                created_at=p.created_at,
                session_count=session_count,
                recording_count=rec_count
            )
        )
    return response


@router.post("/patients", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
def create_patient(payload: PatientCreate, db: Session = Depends(get_db)):
    """Registers a new anonymous patient ID."""
    clean_id = payload.patient_id.strip()
    if not clean_id:
        raise HTTPException(status_code=400, detail="Patient ID cannot be empty.")
        
    existing = db.query(Patient).filter(Patient.patient_id == clean_id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Patient ID '{clean_id}' already exists."
        )

    patient = Patient(patient_id=clean_id, notes=payload.notes)
    db.add(patient)
    db.commit()
    db.refresh(patient)
    return PatientResponse(
        id=patient.id,
        patient_id=patient.patient_id,
        notes=patient.notes,
        created_at=patient.created_at,
        session_count=0,
        recording_count=0
    )


@router.get("/patients/{patient_id}", response_model=PatientResponse)
def get_patient(patient_id: str, db: Session = Depends(get_db)):
    """Retrieves details of a specific patient by ID."""
    p = db.query(Patient).filter(Patient.patient_id == patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail=f"Patient '{patient_id}' not found.")
        
    session_count = db.query(RecordingSession).filter(RecordingSession.patient_id == p.patient_id).count()
    rec_count = db.query(AudioRecording).filter(AudioRecording.patient_id == p.patient_id).count()
    return PatientResponse(
        id=p.id,
        patient_id=p.patient_id,
        notes=p.notes,
        created_at=p.created_at,
        session_count=session_count,
        recording_count=rec_count
    )


@router.get("/patients/{patient_id}/history")
def get_patient_history(patient_id: str, db: Session = Depends(get_db)):
    """Retrieves chronological recording and analysis history for an anonymous patient."""
    p = db.query(Patient).filter(Patient.patient_id == patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail=f"Patient '{patient_id}' not found.")

    recordings = (
        db.query(AudioRecording)
        .filter(AudioRecording.patient_id == patient_id)
        .order_by(desc(AudioRecording.created_at))
        .all()
    )

    history = []
    for r in recordings:
        analysis = r.analysis
        history.append({
            "recording_id": r.recording_id,
            "session_id": r.session_id,
            "patient_id": r.patient_id,
            "recording_location": r.recording_location,
            "original_filename": r.original_filename,
            "duration_seconds": r.duration_seconds,
            "quality_status": r.quality_status,
            "created_at": r.created_at,
            "analysis": {
                "predicted_category": analysis.predicted_category,
                "confidence_score": analysis.confidence_score,
                "review_priority": analysis.review_priority,
                "is_uncertain": analysis.is_uncertain,
                "model_version": analysis.model_version,
                "analyzed_at": analysis.analyzed_at,
            } if analysis else None
        })

    return {
        "patient_id": patient_id,
        "total_recordings": len(history),
        "history": history
    }


@router.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(payload: SessionCreate, db: Session = Depends(get_db)):
    """Creates a new auscultation recording session for a patient."""
    p = db.query(Patient).filter(Patient.patient_id == payload.patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail=f"Patient '{payload.patient_id}' does not exist.")

    # Generate readable unique session id: SES-YYYYMMDD-XXXX
    date_str = datetime.utcnow().strftime("%Y%m%d")
    import uuid
    rand_suffix = uuid.uuid4().hex[:6].upper()
    session_id = f"SES-{date_str}-{rand_suffix}"

    session = RecordingSession(
        session_id=session_id,
        patient_id=payload.patient_id,
        notes=payload.notes
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    return SessionResponse(
        id=session.id,
        session_id=session.session_id,
        patient_id=session.patient_id,
        created_at=session.created_at,
        notes=session.notes,
        recording_count=0
    )


@router.get("/sessions/{session_id}", response_model=SessionResponse)
def get_session(session_id: str, db: Session = Depends(get_db)):
    """Retrieves session metadata and recording count."""
    s = db.query(RecordingSession).filter(RecordingSession.session_id == session_id).first()
    if not s:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    
    rec_count = db.query(AudioRecording).filter(AudioRecording.session_id == session_id).count()
    return SessionResponse(
        id=s.id,
        session_id=s.session_id,
        patient_id=s.patient_id,
        created_at=s.created_at,
        notes=s.notes,
        recording_count=rec_count
    )


@router.get("/patients/{patient_id}/sessions", response_model=List[SessionResponse])
def list_patient_sessions(patient_id: str, db: Session = Depends(get_db)):
    """Lists all recording sessions belonging to a specific patient."""
    sessions = (
        db.query(RecordingSession)
        .filter(RecordingSession.patient_id == patient_id)
        .order_by(desc(RecordingSession.created_at))
        .all()
    )
    res = []
    for s in sessions:
        count = db.query(AudioRecording).filter(AudioRecording.session_id == s.session_id).count()
        res.append(
            SessionResponse(
                id=s.id,
                session_id=s.session_id,
                patient_id=s.patient_id,
                created_at=s.created_at,
                notes=s.notes,
                recording_count=count
            )
        )
    return res


@router.delete("/patients/{patient_id}", status_code=status.HTTP_200_OK)
def delete_patient(patient_id: str, db: Session = Depends(get_db)):
    """Deletes a patient and cascades removal of their sessions, recordings, and files."""
    p = db.query(Patient).filter(Patient.patient_id == patient_id).first()
    if not p:
        raise HTTPException(status_code=404, detail=f"Patient '{patient_id}' not found.")

    # Remove audio and generated visualization files
    recordings = db.query(AudioRecording).filter(AudioRecording.patient_id == patient_id).all()
    from pathlib import Path
    for r in recordings:
        try:
            if r.file_path and Path(r.file_path).exists():
                Path(r.file_path).unlink(missing_ok=True)
            if r.analysis:
                if r.analysis.spectrogram_image_path and Path(r.analysis.spectrogram_image_path).exists():
                    Path(r.analysis.spectrogram_image_path).unlink(missing_ok=True)
                if r.analysis.waveform_data_path and Path(r.analysis.waveform_data_path).exists():
                    Path(r.analysis.waveform_data_path).unlink(missing_ok=True)
        except Exception:
            pass

    db.delete(p)
    db.commit()
    return {"message": f"Patient '{patient_id}' and all associated records deleted successfully."}


@router.post("/patients/clear-all", status_code=status.HTTP_200_OK)
def clear_all_patient_data(db: Session = Depends(get_db)):
    """Wipes all patients, sessions, audio recordings, analysis results, and uploaded/processed files."""
    from pathlib import Path
    from ..config import settings

    # Clean disk files
    for folder in [settings.UPLOAD_DIR, settings.PROCESSED_DIR, settings.REPORTS_DIR]:
        if folder.exists():
            for f in folder.glob("*.*"):
                if f.name != "icbhi_features.joblib": # Preserve the trained feature cache if any
                    try:
                        f.unlink(missing_ok=True)
                    except Exception:
                        pass

    # Clear tables
    db.query(AnalysisResult).delete()
    db.query(AudioRecording).delete()
    db.query(RecordingSession).delete()
    db.query(Patient).delete()
    db.commit()
    return {"message": "All patient, session, and recording data cleared. Database is now fresh."}

