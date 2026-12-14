import React, { useEffect, useState } from 'react';
import {
  Users,
  FolderHeart,
  Mic,
  Cpu,
  AlertTriangle,
  ArrowUpRight,
  PlusCircle,
  RefreshCw,
  FileCheck2,
  Stethoscope
} from 'lucide-react';
import { DashboardStats } from '../types';
import { apiService } from '../services/api';

interface DashboardPageProps {
  onNavigate: (tab: string, context?: any) => void;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({ onNavigate }) => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchStats = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiService.getDashboardStats();
      setStats(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load dashboard metrics from backend.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  return (
    <div>
      {/* Header */}
      <div className="page-header">
        <div>
          <h1 className="page-title">Biomedical Auscultation Dashboard</h1>
          <p className="page-desc">
            Smart Lung Sound Mapping, Acoustic Feature Extraction & Screening Metrics
          </p>
        </div>
        <button className="btn btn-outline btn-sm" onClick={fetchStats} disabled={loading}>
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          <span>Refresh Live Stats</span>
        </button>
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
          <strong>Backend Communication Error:</strong> {error}
        </div>
      )}

      {/* Metrics Grid - Strictly Backend Retrieved Values */}
      <div className="grid-4" style={{ marginBottom: '1.5rem' }}>
        <div className="stat-card">
          <div className="stat-icon-wrapper" style={{ background: '#e0f2fe', color: '#0284c7' }}>
            <Users size={24} />
          </div>
          <div>
            <div className="stat-value">{loading ? '...' : (stats?.total_patients ?? 0)}</div>
            <div className="stat-label">Anonymous Patients</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon-wrapper" style={{ background: '#e0e7ff', color: '#4338ca' }}>
            <FolderHeart size={24} />
          </div>
          <div>
            <div className="stat-value">{loading ? '...' : (stats?.total_sessions ?? 0)}</div>
            <div className="stat-label">Recording Sessions</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon-wrapper" style={{ background: '#d1fae5', color: '#059669' }}>
            <Mic size={24} />
          </div>
          <div>
            <div className="stat-value">{loading ? '...' : (stats?.total_recordings ?? 0)}</div>
            <div className="stat-label">Total Audio Recordings</div>
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-icon-wrapper" style={{ background: '#fef3c7', color: '#d97706' }}>
            <AlertTriangle size={24} />
          </div>
          <div>
            <div className="stat-value">{loading ? '...' : (stats?.recordings_needing_review ?? 0)}</div>
            <div className="stat-label">Requiring Review</div>
          </div>
        </div>
      </div>

      {/* Quick Actions & Recent Activity Grid */}
      <div className="grid-2">
        {/* Quick Actions */}
        <div className="card">
          <div className="card-title">
            <PlusCircle size={18} style={{ color: 'var(--accent-teal)' }} />
            <span>Auscultation Workflow Actions</span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', marginTop: '0.75rem' }}>
            <button
              className="btn btn-outline"
              onClick={() => onNavigate('patients')}
              style={{ justifyContent: 'flex-start', padding: '0.85rem' }}
            >
              <Users size={18} style={{ color: '#0284c7' }} />
              <div style={{ textAlign: 'left' }}>
                <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>Manage Patients</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Register anonymous ID</div>
              </div>
            </button>

            <button
              className="btn btn-outline"
              onClick={() => onNavigate('recording')}
              style={{ justifyContent: 'flex-start', padding: '0.85rem' }}
            >
              <Mic size={18} style={{ color: '#10b981' }} />
              <div style={{ textAlign: 'left' }}>
                <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>New Recording</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Upload WAV audio</div>
              </div>
            </button>

            <button
              className="btn btn-outline"
              onClick={() => onNavigate('lung-map')}
              style={{ justifyContent: 'flex-start', padding: '0.85rem' }}
            >
              <Stethoscope size={18} style={{ color: '#8b5cf6' }} />
              <div style={{ textAlign: 'left' }}>
                <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>Lung Map View</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>8-zone thoracic map</div>
              </div>
            </button>

            <button
              className="btn btn-outline"
              onClick={() => onNavigate('reports')}
              style={{ justifyContent: 'flex-start', padding: '0.85rem' }}
            >
              <FileCheck2 size={18} style={{ color: '#f59e0b' }} />
              <div style={{ textAlign: 'left' }}>
                <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>PDF Reports</div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Download screening doc</div>
              </div>
            </button>
          </div>
        </div>

        {/* Recent Auscultation Activity */}
        <div className="card">
          <div className="card-title">
            <Cpu size={18} style={{ color: 'var(--accent-teal)' }} />
            <span>Recent Auscultation Activity</span>
          </div>

          {loading ? (
            <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>Loading activity logs...</p>
          ) : stats?.recent_activity && stats.recent_activity.length > 0 ? (
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th>Patient</th>
                    <th>Location</th>
                    <th>Quality</th>
                    <th>Classification</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.recent_activity.map((act) => (
                    <tr key={act.recording_id}>
                      <td style={{ fontWeight: 600 }}>{act.patient_id}</td>
                      <td style={{ fontSize: '0.8rem' }}>{act.location.replace(/_/g, ' ')}</td>
                      <td>
                        <span className={`badge ${act.quality === 'acceptable' ? 'badge-green' : 'badge-orange'}`}>
                          {act.quality}
                        </span>
                      </td>
                      <td>
                        <span className={`badge ${act.predicted === 'normal' ? 'badge-green' : act.predicted === 'Unanalyzed' ? 'badge-grey' : 'badge-orange'}`}>
                          {act.predicted}
                        </span>
                      </td>
                      <td>
                        <button
                          className="btn btn-outline btn-sm"
                          onClick={() => onNavigate('analysis', { recordingId: act.recording_id })}
                        >
                          <ArrowUpRight size={14} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div style={{ textAlign: 'center', padding: '1.5rem', color: 'var(--text-muted)' }}>
              No recordings registered in the database yet. Click <strong>New Recording</strong> above to begin.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

