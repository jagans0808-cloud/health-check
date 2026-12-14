from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

# --- Health Check ---
class HealthResponse(BaseModel):
    model_config = {"protected_namespaces": ()}
    status: str
    project_name: str
    version: str
    active_model_loaded: bool
    model_version: Optional[str] = None
    timestamp: datetime


# --- Patient Schemas ---
class PatientBase(BaseModel):
    patient_id: str = Field(..., description="Anonymous patient identifier, e.g. PAT-2024-001")
    notes: Optional[str] = None

class PatientCreate(PatientBase):
    pass

class PatientResponse(PatientBase):
    id: int
    created_at: datetime
    session_count: int = 0
    recording_count: int = 0

    class Config:
        from_attributes = True


# --- Recording Session Schemas ---
class SessionCreate(BaseModel):
    patient_id: str
    notes: Optional[str] = None

class SessionResponse(BaseModel):
    id: int
    session_id: str
    patient_id: str
    created_at: datetime
    notes: Optional[str] = None
    recording_count: int = 0

    class Config:
        from_attributes = True


# --- Audio Quality & Metadata ---
class AudioQualityInfo(BaseModel):
    quality_status: str = Field(..., description="acceptable, poor, silent, clipped, uncertain")
    snr_db: Optional[float] = None
    clipping_ratio: Optional[float] = None
    rms_energy: Optional[float] = None
    duration_seconds: float
    sampling_rate: int
    warnings: List[str] = []


# --- Audio Recording Schemas ---
class AudioRecordingResponse(BaseModel):
    id: int
    recording_id: str
    session_id: str
    patient_id: str
    recording_location: str
    original_filename: str
    file_size_bytes: int
    sampling_rate: int
    duration_seconds: float
    channels: int
    quality_status: str
    quality_notes: Optional[str] = None
    created_at: datetime
    has_analysis: bool = False

    class Config:
        from_attributes = True


# --- Analysis Schemas ---
class WaveformData(BaseModel):
    times: List[float]
    amplitudes: List[float]
    sampling_rate: int
    duration_seconds: float

class AnalysisResultResponse(BaseModel):
    model_config = {"from_attributes": True, "protected_namespaces": ()}
    id: int
    recording_id: str
    predicted_category: str  # normal, crackles, wheezes, combined_crackles_wheezes, unclassified
    confidence_score: Optional[float] = None
    class_probabilities: Optional[Dict[str, float]] = None
    features: Optional[Dict[str, float]] = None
    review_priority: str  # normal, attention, high_priority, uncertain
    review_status: str
    is_uncertain: bool
    uncertainty_reason: Optional[str] = None
    model_version: str
    waveform_url: Optional[str] = None
    spectrogram_url: Optional[str] = None
    analyzed_at: datetime


class AudioAnalysisDetailResponse(BaseModel):
    recording: AudioRecordingResponse
    quality: AudioQualityInfo
    analysis: Optional[AnalysisResultResponse] = None
    waveform: Optional[WaveformData] = None
    spectrogram_url: Optional[str] = None
    audio_stream_url: str


# --- Lung Map Schemas ---
class LungMapZone(BaseModel):
    location_id: str
    name: str
    side: str   # left, right
    view: str   # anterior, posterior
    zone: str   # upper, lower
    has_recording: bool
    recording_id: Optional[str] = None
    quality_status: Optional[str] = None  # acceptable, poor, silent, etc.
    predicted_category: Optional[str] = None
    confidence_score: Optional[float] = None
    review_priority: Optional[str] = None
    color_code: str  # green, orange, red, grey
    created_at: Optional[datetime] = None
    audio_stream_url: Optional[str] = None

class LungMapResponse(BaseModel):
    session_id: str
    patient_id: str
    total_locations: int
    recorded_locations: int
    analyzed_locations: int
    zones: List[LungMapZone]
    legend: Dict[str, str] = {
        "green": "Predicted normal respiratory sound pattern",
        "orange": "Possible abnormal sound pattern (crackles / wheezes)",
        "red": "High-priority review flag (combined adventitious sounds)",
        "grey": "Missing recording, poor quality, or uncertain result"
    }
    disclaimer: str = "Research prototype for educational/experimental auscultation analysis. Not clinically validated for diagnostic use."


# --- Bilateral Comparison Schemas ---
class ComparisonPair(BaseModel):
    zone_name: str
    view: str
    left_location_id: str
    right_location_id: str
    left_recording: Optional[LungMapZone] = None
    right_recording: Optional[LungMapZone] = None
    is_symmetric: Optional[bool] = None
    comparison_notes: str

class BilateralComparisonResponse(BaseModel):
    session_id: str
    patient_id: str
    pairs: List[ComparisonPair]
    summary: str
    disclaimer: str = "Differences between bilateral sounds indicate acoustic variation and require clinical review. Do not interpret as a disease diagnosis."


# --- Report Schema ---
class ReportGenerationResponse(BaseModel):
    session_id: str
    patient_id: str
    filename: str
    download_url: str
    generated_at: datetime
    message: str


# --- Dashboard Stats ---
class DashboardStatsResponse(BaseModel):
    model_config = {"protected_namespaces": ()}
    total_patients: int
    total_sessions: int
    total_recordings: int
    analyzed_recordings: int
    recordings_needing_review: int
    active_model_version: Optional[str] = None
    recent_activity: List[Dict[str, Any]]
