export interface HealthResponse {
  status: string;
  project_name: string;
  version: string;
  active_model_loaded: boolean;
  model_version?: string | null;
  timestamp: string;
}

export interface Patient {
  id: number;
  patient_id: string;
  notes?: string | null;
  created_at: string;
  session_count: number;
  recording_count: number;
}

export interface Session {
  id: number;
  session_id: string;
  patient_id: string;
  created_at: string;
  notes?: string | null;
  recording_count: number;
}

export interface AudioQualityInfo {
  quality_status: 'acceptable' | 'poor' | 'silent' | 'clipped' | 'uncertain';
  snr_db?: number;
  clipping_ratio?: number;
  rms_energy?: number;
  duration_seconds: number;
  sampling_rate: number;
  warnings: string[];
}

export interface AudioRecording {
  id: number;
  recording_id: string;
  session_id: string;
  patient_id: string;
  recording_location: string;
  original_filename: string;
  file_size_bytes: number;
  sampling_rate: number;
  duration_seconds: number;
  channels: number;
  quality_status: string;
  quality_notes?: string | null;
  created_at: string;
  has_analysis: boolean;
}

export interface AnalysisResult {
  id: number;
  recording_id: string;
  predicted_category: 'normal' | 'crackles' | 'wheezes' | 'combined_crackles_wheezes' | 'unclassified';
  confidence_score?: number | null;
  class_probabilities?: Record<string, number> | null;
  features?: Record<string, number> | null;
  review_priority: 'normal' | 'attention' | 'high_priority' | 'uncertain';
  review_status: string;
  is_uncertain: boolean;
  uncertainty_reason?: string | null;
  model_version: string;
  waveform_url?: string;
  spectrogram_url?: string;
  analyzed_at: string;
}

export interface WaveformData {
  times: number[];
  amplitudes: number[];
  sampling_rate: number;
  duration_seconds: number;
  total_points: number;
}

export interface AudioAnalysisDetail {
  recording: AudioRecording;
  quality: AudioQualityInfo;
  analysis?: AnalysisResult | null;
  waveform?: WaveformData | null;
  spectrogram_url?: string | null;
  audio_stream_url: string;
}

export interface LungMapZone {
  location_id: string;
  name: string;
  side: 'left' | 'right';
  view: 'anterior' | 'posterior';
  zone: 'upper' | 'lower';
  has_recording: boolean;
  recording_id?: string | null;
  quality_status?: string | null;
  predicted_category?: string | null;
  confidence_score?: number | null;
  review_priority?: string | null;
  color_code: 'green' | 'orange' | 'red' | 'grey';
  created_at?: string | null;
  audio_stream_url?: string | null;
}

export interface LungMapResponse {
  session_id: string;
  patient_id: string;
  total_locations: number;
  recorded_locations: number;
  analyzed_locations: number;
  zones: LungMapZone[];
  legend: Record<string, string>;
  disclaimer: string;
}

export interface ComparisonPair {
  zone_name: string;
  view: string;
  left_location_id: string;
  right_location_id: string;
  left_recording?: LungMapZone | null;
  right_recording?: LungMapZone | null;
  is_symmetric?: boolean | null;
  comparison_notes: string;
}

export interface BilateralComparisonResponse {
  session_id: string;
  patient_id: string;
  pairs: ComparisonPair[];
  summary: string;
  disclaimer: string;
}

export interface DashboardStats {
  total_patients: number;
  total_sessions: number;
  total_recordings: number;
  analyzed_recordings: number;
  recordings_needing_review: number;
  active_model_version?: string | null;
  recent_activity: Array<{
    recording_id: string;
    patient_id: string;
    session_id: string;
    location: string;
    quality: string;
    predicted: string;
    priority: string;
    timestamp: string;
  }>;
}

export interface StandardLocation {
  id: string;
  name: string;
  side: string;
  view: string;
  zone: string;
}

