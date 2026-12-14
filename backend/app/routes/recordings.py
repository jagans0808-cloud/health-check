import os
import uuid
import shutil
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Patient, RecordingSession, AudioRecording
from ..schemas import AudioRecordingResponse
from ..audio_processing import validate_audio, load_audio, assess_audio_quality

router = APIRouter(prefix="", tags=["Audio Recordings"])


@router.get("/locations")
def list_recording_locations():
    """Returns the configurable standard anatomical auscultation recording locations."""
    return settings.STANDARD_LOCATIONS


@router.post("/recordings/upload", response_model=AudioRecordingResponse, status_code=status.HTTP_201_CREATED)
async def upload_audio_recording(
    file: UploadFile = File(...),
    patient_id: str = Form(...),
    session_id: str = Form(...),
    recording_location: str = Form(...),
    verified_sr: Optional[int] = Form(None),
    db: Session = Depends(get_db)
):
    """
    Accepts, validates, assesses quality, and registers a WAV respiratory audio recording.
    """
    clean_patient_id = patient_id.strip()
    clean_session_id = session_id.strip()
    clean_location = recording_location.strip()

    # 1. Verify Patient & Session exist
    patient = db.query(Patient).filter(Patient.patient_id == clean_patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail=f"Patient '{clean_patient_id}' not found.")

    session = db.query(RecordingSession).filter(RecordingSession.session_id == clean_session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail=f"Session '{clean_session_id}' not found.")

    # 2. Verify anatomical location validity
    valid_loc_ids = [loc["id"] for loc in settings.STANDARD_LOCATIONS]
    if clean_location not in valid_loc_ids:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid location '{clean_location}'. Must be one of {valid_loc_ids}."
        )

    # 3. Check for existing recording at this location in this session
    existing_rec = (
        db.query(AudioRecording)
        .filter(
            AudioRecording.session_id == clean_session_id,
            AudioRecording.recording_location == clean_location
        )
        .first()
    )
    if existing_rec:
        # We can either replace it or inform user. Let's delete the old one cleanly to support re-takes.
        try:
            old_file = Path(existing_rec.file_path)
            if old_file.exists():
                old_file.unlink(missing_ok=True)
        except Exception:
            pass
        db.delete(existing_rec)
        db.commit()

    # 4. Generate safe randomized storage path
    file_uuid = uuid.uuid4().hex
    original_name = file.filename or "recording.wav"
    safe_filename = f"{clean_session_id}_{clean_location}_{file_uuid}.wav"
    destination_path = settings.UPLOAD_DIR / safe_filename

    # Save uploaded bytes to disk
    try:
        with open(destination_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to write audio file: {str(e)}")

    # 5. Audio Validation
    is_valid, error_msg, metadata = validate_audio(destination_path)
    if not is_valid:
        destination_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Audio validation failed: {error_msg}")

    # 6. Quality Assessment
    try:
        audio_data, sr, _ = load_audio(destination_path)
        quality = assess_audio_quality(audio_data, sr)
    except Exception as e:
        destination_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Could not parse audio waveform: {str(e)}")

    # 7. Store recording in database
    rec_id = f"REC-{file_uuid[:8].upper()}"
    recording = AudioRecording(
        recording_id=rec_id,
        session_id=clean_session_id,
        patient_id=clean_patient_id,
        recording_location=clean_location,
        file_path=str(destination_path),
        original_filename=original_name,
        file_size_bytes=metadata["file_size_bytes"],
        sampling_rate=metadata["sampling_rate"],
        duration_seconds=metadata["duration_seconds"],
        channels=metadata["channels"],
        quality_status=quality["quality_status"],
        quality_notes="; ".join(quality["warnings"]) if quality["warnings"] else "Acceptable signal quality"
    )

    db.add(recording)
    db.commit()
    db.refresh(recording)

    return AudioRecordingResponse(
        id=recording.id,
        recording_id=recording.recording_id,
        session_id=recording.session_id,
        patient_id=recording.patient_id,
        recording_location=recording.recording_location,
        original_filename=recording.original_filename,
        file_size_bytes=recording.file_size_bytes,
        sampling_rate=recording.sampling_rate,
        duration_seconds=recording.duration_seconds,
        channels=recording.channels,
        quality_status=recording.quality_status,
        quality_notes=recording.quality_notes,
        created_at=recording.created_at,
        has_analysis=False
    )


@router.get("/recordings/{recording_id}", response_model=AudioRecordingResponse)
def get_recording(recording_id: str, db: Session = Depends(get_db)):
    """Retrieves metadata of a specific audio recording."""
    rec = db.query(AudioRecording).filter(AudioRecording.recording_id == recording_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail=f"Recording '{recording_id}' not found.")
    
    return AudioRecordingResponse(
        id=rec.id,
        recording_id=rec.recording_id,
        session_id=rec.session_id,
        patient_id=rec.patient_id,
        recording_location=rec.recording_location,
        original_filename=rec.original_filename,
        file_size_bytes=rec.file_size_bytes,
        sampling_rate=rec.sampling_rate,
        duration_seconds=rec.duration_seconds,
        channels=rec.channels,
        quality_status=rec.quality_status,
        quality_notes=rec.quality_notes,
        created_at=rec.created_at,
        has_analysis=rec.analysis is not None
    )


@router.get("/recordings", response_model=List[AudioRecordingResponse])
def list_recordings(
    patient_id: Optional[str] = None,
    session_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Retrieves all registered audio recordings, optionally filtered by patient or session."""
    from sqlalchemy import desc
    query = db.query(AudioRecording)
    if patient_id:
        query = query.filter(AudioRecording.patient_id == patient_id)
    if session_id:
        query = query.filter(AudioRecording.session_id == session_id)
    
    records = query.order_by(desc(AudioRecording.created_at)).all()
    return [
        AudioRecordingResponse(
            id=r.id,
            recording_id=r.recording_id,
            session_id=r.session_id,
            patient_id=r.patient_id,
            recording_location=r.recording_location,
            original_filename=r.original_filename,
            file_size_bytes=r.file_size_bytes,
            sampling_rate=r.sampling_rate,
            duration_seconds=r.duration_seconds,
            channels=r.channels,
            quality_status=r.quality_status,
            quality_notes=r.quality_notes,
            created_at=r.created_at,
            has_analysis=r.analysis is not None
        )
        for r in records
    ]


@router.delete("/recordings/{recording_id}", status_code=status.HTTP_200_OK)
def delete_recording(recording_id: str, db: Session = Depends(get_db)):
    """Deletes an audio recording and removes its file, spectrogram, and analysis data."""
    rec = db.query(AudioRecording).filter(AudioRecording.recording_id == recording_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail=f"Recording '{recording_id}' not found.")

    try:
        if rec.file_path and Path(rec.file_path).exists():
            Path(rec.file_path).unlink(missing_ok=True)
        if rec.analysis:
            if rec.analysis.spectrogram_image_path and Path(rec.analysis.spectrogram_image_path).exists():
                Path(rec.analysis.spectrogram_image_path).unlink(missing_ok=True)
            if rec.analysis.waveform_data_path and Path(rec.analysis.waveform_data_path).exists():
                Path(rec.analysis.waveform_data_path).unlink(missing_ok=True)
    except Exception:
        pass

    db.delete(rec)
    db.commit()
    return {"message": f"Recording '{recording_id}' deleted successfully."}


@router.get("/recordings/{recording_id}/stream")
def stream_audio(recording_id: str, db: Session = Depends(get_db)):
    """Streams the audio file for client-side playback."""
    rec = db.query(AudioRecording).filter(AudioRecording.recording_id == recording_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Recording not found.")

    file_path = Path(rec.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Audio file missing from server storage.")

    return FileResponse(
        path=str(file_path),
        media_type="audio/wav",
        filename=rec.original_filename
    )

