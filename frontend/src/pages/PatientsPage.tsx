import React, { useState, useEffect } from 'react';
import { Users, UserPlus, Search, FolderPlus, Clock, AlertCircle, Trash2, RefreshCw } from 'lucide-react';
import { Patient } from '../types';
import { apiService } from '../services/api';

interface PatientsPageProps {
  onNavigate: (tab: string, context?: any) => void;
}

export const PatientsPage: React.FC<PatientsPageProps> = ({ onNavigate }) => {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [search, setSearch] = useState('');
  const [newPatientId, setNewPatientId] = useState('');
  const [notes, setNotes] = useState('');
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const loadPatients = async (query?: string) => {
    setLoading(true);
    try {
      const data = await apiService.listPatients(query);
      setPatients(data);
    } catch (err: any) {
      setError(err.message || 'Could not fetch patient list.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPatients(search);
  }, [search]);

  const handleCreatePatient = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newPatientId.trim()) return;

    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);

    try {
      const created = await apiService.createPatient(newPatientId.trim(), notes.trim() || undefined);
      setSuccessMsg(`Patient '${created.patient_id}' successfully registered.`);
      setNewPatientId('');
      setNotes('');
      loadPatients();
    } catch (err: any) {
      setError(err.message || 'Failed to register patient.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleStartSession = async (patientId: string) => {
    try {
      const newSession = await apiService.createSession(patientId, 'Clinical auscultation session');
      onNavigate('recording', { patientId, sessionId: newSession.session_id });
    } catch (err: any) {
      setError(`Failed to create recording session: ${err.message}`);
    }
  };

  const handleDeletePatient = async (patientId: string) => {
    if (!window.confirm(`Are you sure you want to delete patient '${patientId}' and all their recordings?`)) {
      return;
    }
    setError(null);
    try {
      await apiService.deletePatient(patientId);
      setSuccessMsg(`Patient '${patientId}' deleted.`);
      loadPatients(search);
    } catch (err: any) {
      setError(`Failed to delete patient: ${err.message}`);
    }
  };

  const handleClearAllData = async () => {
    if (!window.confirm('Are you sure you want to CLEAR ALL patient, session, and recording data? The database will be completely fresh.')) {
      return;
    }
    setError(null);
    try {
      await apiService.clearAllData();
      setSuccessMsg('All data has been cleared. Database is now completely fresh.');
      loadPatients();
    } catch (err: any) {
      setError(`Failed to clear data: ${err.message}`);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Anonymous Patient Management</h1>
          <p className="page-desc">
            Privacy-preserving auscultation records. Only anonymous identifiers are stored.
          </p>
        </div>

        {patients.length > 0 && (
          <button
            className="btn btn-outline btn-sm"
            onClick={handleClearAllData}
            style={{ color: '#ef4444', borderColor: '#fca5a5' }}
            title="Wipe all data to start fresh"
          >
            <Trash2 size={14} />
            <span>Clear All Data</span>
          </button>
        )}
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
          <strong>Error:</strong> {error}
        </div>
      )}

      {successMsg && (
        <div style={{
          background: '#d1fae5',
          border: '1px solid #10b981',
          color: '#065f46',
          padding: '0.75rem 1rem',
          borderRadius: '8px',
          marginBottom: '1rem',
          fontSize: '0.875rem'
        }}>
          {successMsg}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(300px, 380px) 1fr', gap: '1.5rem' }}>
        {/* Registration Form Card */}
        <div className="card">
          <div className="card-title">
            <UserPlus size={18} style={{ color: 'var(--accent-teal)' }} />
            <span>Register Anonymous ID</span>
          </div>

          <form onSubmit={handleCreatePatient}>
            <div className="form-group">
              <label className="form-label">Anonymous Patient Identifier *</label>
              <input
                type="text"
                className="form-input"
                placeholder="e.g. PAT-001"
                value={newPatientId}
                onChange={(e) => setNewPatientId(e.target.value)}
                required
              />
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
                Do NOT enter real patient names or protected personal health information.
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Research / Study Notes (Optional)</label>
              <textarea
                className="form-textarea"
                rows={3}
                placeholder="e.g. Baseline auscultation, sitting posture, adult cohort"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
              />
            </div>

            <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={submitting}>
              {submitting ? 'Registering...' : 'Register Patient'}
            </button>
          </form>
        </div>

        {/* Existing Patients List Card */}
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', flexWrap: 'wrap', gap: '0.5rem' }}>
            <div className="card-title" style={{ margin: 0 }}>
              <Users size={18} style={{ color: 'var(--accent-teal)' }} />
              <span>Registered Cohort ({patients.length})</span>
            </div>

            <div style={{ position: 'relative', width: '220px' }}>
              <input
                type="text"
                className="form-input"
                style={{ paddingLeft: '2rem', fontSize: '0.8rem' }}
                placeholder="Search patient ID..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
              <Search size={14} style={{ position: 'absolute', left: '0.7rem', top: '0.75rem', color: '#94a3b8' }} />
            </div>
          </div>

          {loading ? (
            <p style={{ color: 'var(--text-muted)', padding: '1rem' }}>Loading patient database...</p>
          ) : patients.length > 0 ? (
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Patient ID</th>
                    <th>Created</th>
                    <th>Sessions</th>
                    <th>Recordings</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {patients.map((p) => (
                    <tr key={p.patient_id}>
                      <td style={{ fontWeight: 600 }}>{p.patient_id}</td>
                      <td style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                        {new Date(p.created_at).toLocaleDateString()}
                      </td>
                      <td>
                        <span className="badge badge-blue">{p.session_count}</span>
                      </td>
                      <td>
                        <span className="badge badge-grey">{p.recording_count}</span>
                      </td>
                      <td>
                        <div style={{ display: 'flex', gap: '0.4rem', alignItems: 'center' }}>
                          <button
                            className="btn btn-primary btn-sm"
                            onClick={() => handleStartSession(p.patient_id)}
                            title="Start New Session"
                          >
                            <FolderPlus size={13} />
                            <span>New Session</span>
                          </button>
                          <button
                            className="btn btn-outline btn-sm"
                            onClick={() => onNavigate('history', { patientId: p.patient_id })}
                            title="View History"
                          >
                            <Clock size={13} />
                            <span>History</span>
                          </button>
                          <button
                            className="btn btn-outline btn-sm"
                            onClick={() => handleDeletePatient(p.patient_id)}
                            style={{ color: '#ef4444', borderColor: '#fca5a5' }}
                            title="Delete Patient"
                          >
                            <Trash2 size={13} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div style={{ textAlign: 'center', padding: '2.5rem', color: 'var(--text-muted)' }}>
              <AlertCircle size={32} style={{ margin: '0 auto 0.5rem', color: '#94a3b8' }} />
              <p style={{ fontWeight: 600 }}>No patients registered yet</p>
              <p style={{ fontSize: '0.8rem', marginTop: '0.25rem' }}>
                Register an anonymous patient using the form on the left to begin your auscultation recording session.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
