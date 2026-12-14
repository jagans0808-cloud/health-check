import {
  HealthResponse,
  DashboardStats,
  Patient,
  Session,
  AudioRecording,
  AudioAnalysisDetail,
  AnalysisResult,
  LungMapResponse,
  BilateralComparisonResponse,
  StandardLocation
} from '../types';

const API_BASE_URL = '/api';

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let errorDetail = 'Network request failed';
    try {
      const errJson = await response.json();
      errorDetail = errJson.detail || errJson.message || JSON.stringify(errJson);
    } catch {
      errorDetail = `HTTP ${response.status}: ${response.statusText}`;
    }
    throw new Error(errorDetail);
  }
  return response.json();
}

export const apiService = {
  // System Health
  async getHealth(): Promise<HealthResponse> {
    const res = await fetch(`${API_BASE_URL}/health`);
    return handleResponse<HealthResponse>(res);
  },

  // Dashboard Stats
  async getDashboardStats(): Promise<DashboardStats> {
    const res = await fetch(`${API_BASE_URL}/dashboard/stats`);
    return handleResponse<DashboardStats>(res);
  },

  // Patients
  async listPatients(search?: string): Promise<Patient[]> {
    const endpoint = search
      ? `${API_BASE_URL}/patients?search=${encodeURIComponent(search)}`
      : `${API_BASE_URL}/patients`;
    const res = await fetch(endpoint);
    return handleResponse<Patient[]>(res);
  },

  async createPatient(patient_id: string, notes?: string): Promise<Patient> {
    const res = await fetch(`${API_BASE_URL}/patients`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ patient_id, notes }),
    });
    return handleResponse<Patient>(res);
  },

  async getPatient(patient_id: string): Promise<Patient> {
    const res = await fetch(`${API_BASE_URL}/patients/${encodeURIComponent(patient_id)}`);
    return handleResponse<Patient>(res);
  },

  async getPatientHistory(patient_id: string): Promise<any> {
    const res = await fetch(`${API_BASE_URL}/patients/${encodeURIComponent(patient_id)}/history`);
    return handleResponse<any>(res);
  },

  async deletePatient(patient_id: string): Promise<{ message: string }> {
    const res = await fetch(`${API_BASE_URL}/patients/${encodeURIComponent(patient_id)}`, {
      method: 'DELETE',
    });
    return handleResponse<{ message: string }>(res);
  },

  async clearAllData(): Promise<{ message: string }> {
    const res = await fetch(`${API_BASE_URL}/patients/clear-all`, {
      method: 'POST',
    });
    return handleResponse<{ message: string }>(res);
  },

  // Sessions
  async createSession(patient_id: string, notes?: string): Promise<Session> {
    const res = await fetch(`${API_BASE_URL}/sessions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ patient_id, notes }),
    });
    return handleResponse<Session>(res);
  },

  async getSession(session_id: string): Promise<Session> {
    const res = await fetch(`${API_BASE_URL}/sessions/${encodeURIComponent(session_id)}`);
    return handleResponse<Session>(res);
  },

  async listPatientSessions(patient_id: string): Promise<Session[]> {
    const res = await fetch(`${API_BASE_URL}/patients/${encodeURIComponent(patient_id)}/sessions`);
    return handleResponse<Session[]>(res);
  },

  // Locations
  async getLocations(): Promise<StandardLocation[]> {
    const res = await fetch(`${API_BASE_URL}/locations`);
    return handleResponse<StandardLocation[]>(res);
  },

  // Recordings
  async uploadRecording(formData: FormData): Promise<AudioRecording> {
    const res = await fetch(`${API_BASE_URL}/recordings/upload`, {
      method: 'POST',
      body: formData,
    });
    return handleResponse<AudioRecording>(res);
  },

  async getRecording(recording_id: string): Promise<AudioRecording> {
    const res = await fetch(`${API_BASE_URL}/recordings/${encodeURIComponent(recording_id)}`);
    return handleResponse<AudioRecording>(res);
  },

  async listRecordings(patient_id?: string, session_id?: string): Promise<AudioRecording[]> {
    const params = new URLSearchParams();
    if (patient_id) params.append('patient_id', patient_id);
    if (session_id) params.append('session_id', session_id);
    const queryString = params.toString() ? `?${params.toString()}` : '';
    const res = await fetch(`${API_BASE_URL}/recordings${queryString}`);
    return handleResponse<AudioRecording[]>(res);
  },

  async deleteRecording(recording_id: string): Promise<{ message: string }> {
    const res = await fetch(`${API_BASE_URL}/recordings/${encodeURIComponent(recording_id)}`, {
      method: 'DELETE',
    });
    return handleResponse<{ message: string }>(res);
  },

  getAudioStreamUrl(recording_id: string): string {
    return `${API_BASE_URL}/recordings/${encodeURIComponent(recording_id)}/stream`;
  },

  // Analysis
  async runAnalysis(recording_id: string): Promise<AnalysisResult> {
    const res = await fetch(`${API_BASE_URL}/analysis/${encodeURIComponent(recording_id)}`, {
      method: 'POST',
    });
    return handleResponse<AnalysisResult>(res);
  },

  async getAnalysisDetail(recording_id: string): Promise<AudioAnalysisDetail> {
    const res = await fetch(`${API_BASE_URL}/analysis/${encodeURIComponent(recording_id)}`);
    return handleResponse<AudioAnalysisDetail>(res);
  },

  getSpectrogramUrl(recording_id: string): string {
    return `${API_BASE_URL}/analysis/${encodeURIComponent(recording_id)}/spectrogram`;
  },

  // Lung Map & Bilateral Comparison
  async getLungMap(session_id: string): Promise<LungMapResponse> {
    const res = await fetch(`${API_BASE_URL}/sessions/${encodeURIComponent(session_id)}/lung-map`);
    return handleResponse<LungMapResponse>(res);
  },

  async getBilateralComparison(session_id: string): Promise<BilateralComparisonResponse> {
    const res = await fetch(`${API_BASE_URL}/sessions/${encodeURIComponent(session_id)}/bilateral-comparison`);
    return handleResponse<BilateralComparisonResponse>(res);
  },

  // Reports
  getReportPdfUrl(session_id: string): string {
    return `${API_BASE_URL}/reports/${encodeURIComponent(session_id)}`;
  },
};

