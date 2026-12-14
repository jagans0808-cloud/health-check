import React, { useState, useEffect } from 'react';
import { History, Search, ArrowUpRight, AlertCircle, RefreshCw } from 'lucide-react';
import { Patient } from '../types';
import { apiService } from '../services/api';

interface HistoryPageProps {
  initialPatientId?: string;
  onNavigate: (tab: string, context?: any) => void;
}

export const HistoryPage: React.FC<HistoryPageProps> = ({ initialPatientId, onNavigate }) => {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState(initialPatientId || '');
  const [historyList, setHistoryList] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiService.listPatients().then((pList) => {
      setPatients(pList);
      if (pList.length > 0 && !selectedPatientId) {
        setSelectedPatientId(pList[0].patient_id);
      }
    }).catch(console.error);
  }, []);

  const fetchHistory = async (patientId: string) => {
    if (!patientId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiService.getPatientHistory(patientId);
      setHistoryList(data.history || []);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch recording history.');
      setHistoryList([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedPatientId) {
      fetchHistory(selectedPatientId);
    }
  }, [selectedPatientId]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Auscultation Recording History</h1>
          <p className="page-desc">
            Chronological audit log of acoustic auscultation files and analysis states.
          </p>
        </div>

        {/* Patient Selector */}
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <select
            className="form-select"
            style={{ width: 'auto', minWidth: '220px' }}
            value={selectedPatientId}
            onChange={(e) => setSelectedPatientId(e.target.value)}
          >
            {patients.map((p) => (
              <option key={p.patient_id} value={p.patient_id}>
                {p.patient_id} ({p.recording_count} total records)
              </option>
            ))}
          </select>

          <button
            className="btn btn-outline btn-sm"
            onClick={() => fetchHistory(selectedPatientId)}
            disabled={loading || !selectedPatientId}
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

      <div className="card">
        <div className="card-title">
          <History size={18} style={{ color: 'var(--accent-teal)' }} />
          <span>Patient {selectedPatientId} History ({historyList.length} Recordings)</span>
        </div>

        {loading ? (
          <p style={{ color: 'var(--text-muted)', padding: '1.5rem' }}>Loading patient history records...</p>
        ) : historyList.length > 0 ? (
          <div className="table-container">
            <table className="table">
              <thead>
                <tr>
                  <th>Recording ID</th>
                  <th>Session ID</th>
                  <th>Anatomical Location</th>
                  <th>Quality</th>
                  <th>Analysis Verdict</th>
                  <th>Confidence Score</th>
                  <th>Review Priority</th>
                  <th>Recorded At</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {historyList.map((rec) => {
                  const a = rec.analysis;
                  return (
                    <tr key={rec.recording_id}>
                      <td style={{ fontWeight: 600 }}><code>{rec.recording_id}</code></td>
                      <td style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>{rec.session_id}</td>
                      <td>{rec.recording_location.replace(/_/g, ' ')}</td>
                      <td>
                        <span className={`badge ${rec.quality_status === 'acceptable' ? 'badge-green' : 'badge-orange'}`}>
                          {rec.quality_status}
                        </span>
                      </td>
                      <td>
                        {a ? (
                          <span className={`badge ${a.predicted_category === 'normal' ? 'badge-green' : 'badge-orange'}`}>
                            {a.predicted_category}
                          </span>
                        ) : (
                          <span className="badge badge-grey">Unanalyzed</span>
                        )}
                      </td>
                      <td>
                        {a?.confidence_score !== null && a?.confidence_score !== undefined
                          ? `${(a.confidence_score * 100).toFixed(1)}%`
                          : 'N/A'}
                      </td>
                      <td>
                        {a ? (
                          <span className={`badge ${a.review_priority === 'high_priority' ? 'badge-red' : a.review_priority === 'attention' ? 'badge-orange' : 'badge-grey'}`}>
                            {a.review_priority}
                          </span>
                        ) : '-'}
                      </td>
                      <td style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                        {new Date(rec.created_at).toLocaleString()}
                      </td>
                      <td>
                        <button
                          className="btn btn-outline btn-sm"
                          onClick={() => onNavigate('analysis', { recordingId: rec.recording_id })}
                          title="Open Analysis"
                        >
                          <ArrowUpRight size={14} />
                          <span>View</span>
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <div style={{ textAlign: 'center', padding: '2.5rem', color: 'var(--text-muted)' }}>
            <AlertCircle size={32} style={{ margin: '0 auto 0.5rem', color: '#94a3b8' }} />
            <p>No audio recordings found for patient {selectedPatientId}.</p>
          </div>
        )}
      </div>
    </div>
  );
};

