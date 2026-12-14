from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from .database import Base

class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(String(64), unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    notes = Column(Text, nullable=True)

    # Relationships
    sessions = relationship("RecordingSession", back_populates="patient", cascade="all, delete-orphan")
    recordings = relationship("AudioRecording", back_populates="patient", cascade="all, delete-orphan")


class RecordingSession(Base):
    __tablename__ = "recording_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), unique=True, index=True, nullable=False)
    patient_id = Column(String(64), ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    notes = Column(Text, nullable=True)

    # Relationships
    patient = relationship("Patient", back_populates="sessions")
    recordings = relationship("AudioRecording", back_populates="session", cascade="all, delete-orphan")


class AudioRecording(Base):
    __tablename__ = "audio_recordings"

    id = Column(Integer, primary_key=True, index=True)
    recording_id = Column(String(64), unique=True, index=True, nullable=False)
    session_id = Column(String(64), ForeignKey("recording_sessions.session_id", ondelete="CASCADE"), nullable=False, index=True)
    patient_id = Column(String(64), ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Anatomical zone identifier (e.g., 'left_upper_anterior')
    recording_location = Column(String(64), nullable=False, index=True)
    
    # File storage references
    file_path = Column(String(256), nullable=False)
    original_filename = Column(String(256), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    
    # Audio metadata
    sampling_rate = Column(Integer, nullable=False)
    duration_seconds = Column(Float, nullable=False)
    channels = Column(Integer, default=1, nullable=False)
    
    # Audio Quality Assessment
    quality_status = Column(String(32), default="acceptable", nullable=False)  # acceptable, poor, silent, clipped, uncertain
    quality_notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    session = relationship("RecordingSession", back_populates="recordings")
    patient = relationship("Patient", back_populates="recordings")
    analysis = relationship("AnalysisResult", back_populates="recording", uselist=False, cascade="all, delete-orphan")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    recording_id = Column(String(64), ForeignKey("audio_recordings.recording_id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    
    # Classification result
    predicted_category = Column(String(64), nullable=False)  # normal, crackles, wheezes, combined_crackles_wheezes, unclassified
    confidence_score = Column(Float, nullable=True)          # Uncalibrated model confidence (0.0 to 1.0)
    class_probabilities = Column(Text, nullable=True)        # JSON string of per-class probabilities
    features_json = Column(Text, nullable=True)              # JSON string of extracted acoustic features
    
    # Review & Uncertainty Flags
    review_priority = Column(String(32), default="normal", nullable=False)  # normal, attention, high_priority, uncertain
    review_status = Column(String(32), default="unreviewed", nullable=False) # unreviewed, reviewed, flagged
    is_uncertain = Column(Boolean, default=False, nullable=False)
    uncertainty_reason = Column(Text, nullable=True)
    
    # Model tracking
    model_version = Column(String(64), nullable=False)
    
    # Visualization references (paths to generated waveform JSON and spectrogram PNG)
    waveform_data_path = Column(String(256), nullable=True)
    spectrogram_image_path = Column(String(256), nullable=True)
    
    analyzed_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationship
    recording = relationship("AudioRecording", back_populates="analysis")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, index=True)
    version_tag = Column(String(64), unique=True, index=True, nullable=False)
    model_type = Column(String(64), nullable=False)
    is_active = Column(Boolean, default=False, nullable=False)
    classes_json = Column(Text, nullable=False)
    metrics_json = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

