import React, { useState, useEffect } from 'react';
import { MapPin, RefreshCw, Columns, FileText, AlertCircle } from 'lucide-react';
import { LungMapResponse, Patient, Session } from '../types';
import { apiService } from '../services/api';
import { LungMapViewer } from '../components/LungMapViewer';

interface LungMapPageProps {
  initialSessionId?: string;
  onNavigate: (tab: string, context?: any) => void;
}

export const LungMapPage: React.FC<LungMapPageProps> = ({ initialSessionId, onNavigate }) => {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState('');
  const [selectedSessionId, setSelectedSessionId] = useState(initialSessionId || '');

  const [lungMap, setLungMap] = useState<LungMapResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Initial fetch of patients
    apiService.listPatients().then((pList) => {
      setPatients(pList);
      if (pList.length > 0 && !selectedPatientId) {
        setSelectedPatientId(pList[0].patient_id);
      }
    }).catch(console.error);
  }, []);

  useEffect(() => {
    if (selectedPatientId) {
      apiService.listPatientSessions(selectedPatientId).then((sList) => {
        setSessions(sList);
        if (sList.length > 0) {
          // If initialSessionId is in this list, pick it, else pick the latest
          const matched = sList.find((s) => s.session_id === selectedSessionId);
          if (!matched) {
            setSelectedSessionId(sList[0].session_id);
          }
        } else {
          setSelectedSessionId('');
          setLungMap(null);
        }
      }).catch(console.error);
    }
  }, [selectedPatientId]);

  const loadLungMap = async (sessId: string) => {
    if (!sessId) return;
    setLoading(true);
    setError(null);
    try {
      const mapData = await apiService.getLungMap(sessId);
      setLungMap(mapData);
    } catch (err: any) {
      setError(err.message || 'Failed to load lung map.');
      setLungMap(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedSessionId) {
      loadLungMap(selectedSessionId);
    }
  }, [selectedSessionId]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Interactive Lung Mapping System</h1>
          <p className="page-desc">
            Spatial 8-zone anatomical auscultation mapping across anterior and posterior thoracic sites.
          </p>
        </div>

        {/* Session Selector Controls */}
        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center', flexWrap: 'wrap' }}>
          <select
            className="form-select"
            style={{ width: 'auto', minWidth: '160px' }}
            value={selectedPatientId}
            onChange={(e) => setSelectedPatientId(e.target.value)}
          >
            {patients.map((p) => (
              <option key={p.patient_id} value={p.patient_id}>
                Patient: {p.patient_id}
              </option>
            ))}
          </select>

          <select
            className="form-select"
            style={{ width: 'auto', minWidth: '200px' }}
            value={selectedSessionId}
            onChange={(e) => setSelectedSessionId(e.target.value)}
            disabled={sessions.length === 0}
          >
            {sessions.map((s) => (
              <option key={s.session_id} value={s.session_id}>
                Session: {s.session_id}
              </option>
            ))}
          </select>

          <button
            className="btn btn-outline btn-sm"
            onClick={() => loadLungMap(selectedSessionId)}
            disabled={loading || !selectedSessionId}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          </button>
        </div>
      </div>

      {error && (
        <div style={{
          background: '#fee2e2',
          border: '1px solid #ef4444',
          color: '#991b1b',
          padding: '0.75rem 1rem',
          borderRadius: '8px',
          marginBottom: '1rem',
          fontSize: '0.875rem'
        }}>
          {error}
        </div>
      )}

      {/* Session Coverage Summary Bar */}
      {lungMap && (
        <div className="card" style={{ marginBottom: '1.25rem', padding: '0.85rem 1.25rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '1rem' }}>
          <div style={{ display: 'flex', gap: '1.5rem', alignItems: 'center' }}>
            <div>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Session ID:</span>{' '}
              <strong style={{ fontSize: '0.9rem' }}>{lungMap.session_id}</strong>
            </div>
            <div>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Locations Recorded:</span>{' '}
              <span className="badge badge-blue">{lungMap.recorded_locations} / {lungMap.total_locations}</span>
            </div>
            <div>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Analyzed:</span>{' '}
              <span className="badge badge-green">{lungMap.analyzed_locations}</span>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '0.5rem' }}>
            <button
              className="btn btn-outline btn-sm"
              onClick={() => onNavigate('comparison', { sessionId: lungMap.session_id })}
            >
              <Columns size={14} />
              <span>Bilateral Comparison</span>
            </button>
            <button
              className="btn btn-primary btn-sm"
              onClick={() => onNavigate('reports', { sessionId: lungMap.session_id })}
            >
              <FileText size={14} />
              <span>Generate PDF Report</span>
            </button>
          </div>
        </div>
      )}

      {/* Main Lung Map Visualization */}
      {lungMap ? (
        <LungMapViewer
          zones={lungMap.zones}
          onNavigateToAnalysis={(recId) => onNavigate('analysis', { recordingId: recId })}
          onNavigateToRecord={(locId) => onNavigate('recording', { patientId: selectedPatientId, sessionId: selectedSessionId, location: locId })}
        />
      ) : (
        <div className="card" style={{ textAlign: 'center', padding: '3.5rem 1rem', color: 'var(--text-muted)' }}>
          <AlertCircle size={36} style={{ margin: '0 auto 0.75rem', color: '#94a3b8' }} />
          <h3>No Recording Session Selected</h3>
          <p style={{ fontSize: '0.875rem', marginTop: '0.25rem' }}>
            Please select a patient and recording session to visualize anatomical auscultation results.
          </p>
        </div>
      )}
    </div>
  );
};

