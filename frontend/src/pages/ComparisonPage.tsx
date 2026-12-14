import React, { useState, useEffect } from 'react';
import { Columns, CheckCircle2, AlertTriangle, HelpCircle, ShieldAlert, RefreshCw } from 'lucide-react';
import { BilateralComparisonResponse, Patient, Session } from '../types';
import { apiService } from '../services/api';

interface ComparisonPageProps {
  initialSessionId?: string;
  onNavigate: (tab: string, context?: any) => void;
}

export const ComparisonPage: React.FC<ComparisonPageProps> = ({ initialSessionId, onNavigate }) => {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState('');
  const [selectedSessionId, setSelectedSessionId] = useState(initialSessionId || '');

  const [comparisonData, setComparisonData] = useState<BilateralComparisonResponse | null>(null);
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

  useEffect(() => {
    if (selectedPatientId) {
      apiService.listPatientSessions(selectedPatientId).then((sList) => {
        setSessions(sList);
        if (sList.length > 0) {
          const matched = sList.find((s) => s.session_id === selectedSessionId);
          if (!matched) {
            setSelectedSessionId(sList[0].session_id);
          }
        } else {
          setSelectedSessionId('');
          setComparisonData(null);
        }
      }).catch(console.error);
    }
  }, [selectedPatientId]);

  const loadComparison = async (sessId: string) => {
    if (!sessId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiService.getBilateralComparison(sessId);
      setComparisonData(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load bilateral comparisons.');
      setComparisonData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedSessionId) {
      loadComparison(selectedSessionId);
    }
  }, [selectedSessionId]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Bilateral Contralateral Symmetry Comparison</h1>
          <p className="page-desc">
            Side-by-side comparison of acoustic sound characteristics across paired left and right hemithorax zones.
          </p>
        </div>

        {/* Session Selector */}
        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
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
            onClick={() => loadComparison(selectedSessionId)}
            disabled={loading || !selectedSessionId}
          >
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          </button>
        </div>
      </div>

      {/* Mandatory Non-Diagnostic Disclaimer */}
      <div className="disclaimer-banner">
        <ShieldAlert size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
        <div>
          <strong>Bilateral Analysis Note:</strong> Contralateral acoustic differences indicate asymmetrical sound transmission
          (e.g., localized consolidation, pleural effusion, or positioning discrepancy).
          Differences do <strong>NOT</strong> automatically establish a medical diagnosis and require professional clinical examination.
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

      {comparisonData ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          {/* Summary Banner */}
          <div className="card" style={{ background: '#f8fafc', padding: '0.85rem 1.25rem' }}>
            <div style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--primary-dark)' }}>
              Overall Session Symmetry Summary:
            </div>
            <div style={{ fontSize: '0.85rem', color: '#475569', marginTop: '0.2rem' }}>
              {comparisonData.summary}
            </div>
          </div>

          {/* Paired Zone Comparison Cards */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {comparisonData.pairs.map((pair, index) => {
              const l = pair.left_recording;
              const r = pair.right_recording;

              return (
                <div key={index} className="card">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem', borderBottom: '1px solid #f1f5f9', paddingBottom: '0.5rem' }}>
                    <div>
                      <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--primary-dark)' }}>
                        {pair.zone_name} ({pair.view} View)
                      </h3>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                        Comparing Left ({pair.left_location_id}) vs. Right ({pair.right_location_id})
                      </div>
                    </div>

                    <div>
                      {pair.is_symmetric === true && (
                        <span className="badge badge-green" style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                          <CheckCircle2 size={13} />
                          <span>Symmetric</span>
                        </span>
                      )}
                      {pair.is_symmetric === false && (
                        <span className="badge badge-orange" style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                          <AlertTriangle size={13} />
                          <span>Asymmetric</span>
                        </span>
                      )}
                      {pair.is_symmetric === null && (
                        <span className="badge badge-grey" style={{ display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
                          <HelpCircle size={13} />
                          <span>Incomplete Pair</span>
                        </span>
                      )}
                    </div>
                  </div>

                  {/* Left vs Right Columns */}
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem', marginBottom: '0.75rem' }}>
                    {/* Left Hemithorax */}
                    <div style={{ background: '#f8fafc', padding: '0.85rem', borderRadius: '8px', borderLeft: '4px solid var(--accent-teal)' }}>
                      <div style={{ fontWeight: 600, fontSize: '0.85rem', color: 'var(--primary-dark)', marginBottom: '0.4rem' }}>
                        LEFT LUNG LOCATION
                      </div>
                      {l?.has_recording ? (
                        <div style={{ fontSize: '0.8rem', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                          <div>Recording: <code>{l.recording_id}</code></div>
                          <div>Quality: <span className="badge badge-grey">{l.quality_status}</span></div>
                          <div>
                            Classified As:{' '}
                            <span className={`badge badge-${l.color_code}`}>
                              {l.predicted_category || 'Unclassified'}
                            </span>
                          </div>
                          <div>
                            Confidence Score:{' '}
                            <strong>
                              {l.confidence_score ? `${(l.confidence_score * 100).toFixed(1)}%` : 'N/A'}
                            </strong>
                          </div>
                        </div>
                      ) : (
                        <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', fontStyle: 'italic' }}>
                          No recording captured for left contralateral site.
                        </div>
                      )}
                    </div>

                    {/* Right Hemithorax */}
                    <div style={{ background: '#f8fafc', padding: '0.85rem', borderRadius: '8px', borderLeft: '4px solid #0284c7' }}>
                      <div style={{ fontWeight: 600, fontSize: '0.85rem', color: 'var(--primary-dark)', marginBottom: '0.4rem' }}>
                        RIGHT LUNG LOCATION
                      </div>
                      {r?.has_recording ? (
                        <div style={{ fontSize: '0.8rem', display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
                          <div>Recording: <code>{r.recording_id}</code></div>
                          <div>Quality: <span className="badge badge-grey">{r.quality_status}</span></div>
                          <div>
                            Classified As:{' '}
                            <span className={`badge badge-${r.color_code}`}>
                              {r.predicted_category || 'Unclassified'}
                            </span>
                          </div>
                          <div>
                            Confidence Score:{' '}
                            <strong>
                              {r.confidence_score ? `${(r.confidence_score * 100).toFixed(1)}%` : 'N/A'}
                            </strong>
                          </div>
                        </div>
                      ) : (
                        <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', fontStyle: 'italic' }}>
                          No recording captured for right contralateral site.
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Contralateral Observations / Notes */}
                  <div style={{ fontSize: '0.8rem', color: '#475569', background: '#ffffff', padding: '0.6rem 0.85rem', borderRadius: '6px', border: '1px solid #e2e8f0' }}>
                    <strong>Observation:</strong> {pair.comparison_notes}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      ) : (
        <div className="card" style={{ textAlign: 'center', padding: '3.5rem 1rem', color: 'var(--text-muted)' }}>
          <Columns size={36} style={{ margin: '0 auto 0.75rem', color: '#94a3b8' }} />
          <h3>No Session Loaded for Bilateral Comparison</h3>
          <p style={{ fontSize: '0.875rem', marginTop: '0.25rem' }}>
            Select a session with contralateral auscultation recordings to evaluate bilateral acoustic symmetry.
          </p>
        </div>
      )}
    </div>
  );
};

