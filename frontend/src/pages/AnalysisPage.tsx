import React, { useState, useEffect } from 'react';
import { Cpu, Play, RefreshCw, AlertTriangle, ShieldCheck, Activity, Info, ListFilter } from 'lucide-react';
import { AudioAnalysisDetail, AudioRecording } from '../types';
import { apiService } from '../services/api';
import { WaveformViewer } from '../components/WaveformViewer';
import { AudioPlayer } from '../components/AudioPlayer';

interface AnalysisPageProps {
  initialRecordingId?: string;
  onNavigate: (tab: string, context?: any) => void;
}

export const AnalysisPage: React.FC<AnalysisPageProps> = ({ initialRecordingId, onNavigate }) => {
  const [recordingsList, setRecordingsList] = useState<AudioRecording[]>([]);
  const [recordingIdInput, setRecordingIdInput] = useState(initialRecordingId || '');
  const [analysisDetail, setAnalysisDetail] = useState<AudioAnalysisDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadRecordings = async () => {
    try {
      const list = await apiService.listRecordings();
      setRecordingsList(list);
      if (list.length > 0 && !initialRecordingId && !recordingIdInput) {
        setRecordingIdInput(list[0].recording_id);
        fetchAnalysis(list[0].recording_id);
      }
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadRecordings();
  }, []);

  const fetchAnalysis = async (recId: string) => {
    if (!recId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiService.getAnalysisDetail(recId);
      setAnalysisDetail(data);
    } catch (err: any) {
      setError(err.message || 'Failed to retrieve analysis.');
      setAnalysisDetail(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (initialRecordingId) {
      setRecordingIdInput(initialRecordingId);
      fetchAnalysis(initialRecordingId);
    }
  }, [initialRecordingId]);

  const handleSelectRecording = (recId: string) => {
    setRecordingIdInput(recId);
    fetchAnalysis(recId);
  };

  const handleRunAnalysis = async () => {
    if (!recordingIdInput) return;
    setAnalyzing(true);
    setError(null);
    try {
      await apiService.runAnalysis(recordingIdInput);
      await fetchAnalysis(recordingIdInput);
    } catch (err: any) {
      setError(`Analysis failed: ${err.message}`);
    } finally {
      setAnalyzing(false);
    }
  };

  const analysis = analysisDetail?.analysis;
  const quality = analysisDetail?.quality;
  const rec = analysisDetail?.recording;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Acoustic Signal & Spectral Analysis</h1>
          <p className="page-desc">
            Waveform morphology, Mel-spectrogram, acoustic feature vectors, and AI classification outputs.
          </p>
        </div>

        {/* Recording Selector & Manual Search */}
        <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', flexWrap: 'wrap' }}>
          {recordingsList.length > 0 && (
            <select
              className="form-select"
              style={{ width: 'auto', minWidth: '280px' }}
              value={recordingIdInput}
              onChange={(e) => handleSelectRecording(e.target.value)}
            >
              <option value="">-- Choose from Recordings ({recordingsList.length}) --</option>
              {recordingsList.map((r) => (
                <option key={r.recording_id} value={r.recording_id}>
                  {r.recording_location.replace(/_/g, ' ').toUpperCase()} • {r.patient_id} ({r.recording_id})
                </option>
              ))}
            </select>
          )}

          <input
            type="text"
            className="form-input"
            style={{ width: '180px' }}
            placeholder="Or enter REC-ID..."
            value={recordingIdInput}
            onChange={(e) => setRecordingIdInput(e.target.value)}
          />
          <button
            className="btn btn-primary btn-sm"
            onClick={() => fetchAnalysis(recordingIdInput)}
            disabled={loading || !recordingIdInput}
          >
            Load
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
          marginBottom: '1.25rem',
          fontSize: '0.875rem'
        }}>
          {error}
        </div>
      )}

      {analysisDetail ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          {/* Top Row: Recording Overview & ML Verdict */}
          <div className="grid-2">
            {/* Classification & Confidence Box */}
            <div className="card">
              <div className="card-title">
                <Cpu size={18} style={{ color: 'var(--accent-teal)' }} />
                <span>AI Classification Output</span>
              </div>

              {analysis ? (
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
                    <div>
                      <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Predicted Sound Pattern:</span>
                      <h2 style={{
                        fontSize: '1.6rem',
                        fontWeight: 700,
                        textTransform: 'capitalize',
                        color: analysis.predicted_category === 'normal' ? '#10b981' : analysis.predicted_category === 'unclassified' ? '#64748b' : '#f59e0b'
                      }}>
                        {analysis.predicted_category.replace(/_/g, ' ')}
                      </h2>
                    </div>

                    <div style={{ textAlign: 'right' }}>
                      <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>Model Score (Uncalibrated):</span>
                      <div style={{ fontSize: '1.4rem', fontWeight: 700, color: 'var(--primary-dark)' }}>
                        {analysis.confidence_score !== null && analysis.confidence_score !== undefined
                          ? `${(analysis.confidence_score * 100).toFixed(1)}%`
                          : 'N/A'}
                      </div>
                    </div>
                  </div>

                  {/* Priority and Uncertainty Warning */}
                  {analysis.is_uncertain && (
                    <div style={{
                      background: '#fffbeb',
                      border: '1px solid #fde68a',
                      color: '#92400e',
                      padding: '0.65rem 0.85rem',
                      borderRadius: '6px',
                      fontSize: '0.8rem',
                      marginBottom: '1rem',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '0.5rem'
                    }}>
                      <AlertTriangle size={16} style={{ flexShrink: 0 }} />
                      <span><strong>Uncertainty Flag:</strong> {analysis.uncertainty_reason}</span>
                    </div>
                  )}

                  {/* Class Probabilities Bar Graph */}
                  {analysis.class_probabilities && (
                    <div style={{ marginTop: '0.75rem' }}>
                      <div style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.4rem' }}>
                        Heuristic Class Probabilities:
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
                        {Object.entries(analysis.class_probabilities).map(([cls, prob]) => (
                          <div key={cls}>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem' }}>
                              <span style={{ textTransform: 'capitalize' }}>{cls.replace(/_/g, ' ')}</span>
                              <strong>{(prob * 100).toFixed(1)}%</strong>
                            </div>
                            <div style={{ height: '6px', background: '#e2e8f0', borderRadius: '3px', overflow: 'hidden', marginTop: '2px' }}>
                              <div
                                style={{
                                  width: `${prob * 100}%`,
                                  height: '100%',
                                  background: cls === analysis.predicted_category ? 'var(--accent-teal)' : '#94a3b8'
                                }}
                              />
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <div style={{ marginTop: '1rem', fontSize: '0.75rem', color: 'var(--text-muted)', display: 'flex', justifyContent: 'space-between' }}>
                    <span>Model: <strong>{analysis.model_version}</strong></span>
                    <span>Analyzed: {new Date(analysis.analyzed_at).toLocaleString()}</span>
                  </div>
                </div>
              ) : (
                <div style={{ textAlign: 'center', padding: '1.5rem', color: 'var(--text-muted)' }}>
                  <p style={{ marginBottom: '1rem' }}>This recording has not yet been processed through feature extraction and AI inference.</p>
                  <button
                    className="btn btn-primary"
                    onClick={handleRunAnalysis}
                    disabled={analyzing}
                  >
                    <Cpu size={16} />
                    <span>{analyzing ? 'Processing Audio & Features...' : 'Execute Analysis'}</span>
                  </button>
                </div>
              )}
            </div>

            {/* Audio Metadata & Quality Checks */}
            <div className="card">
              <div className="card-title">
                <ShieldCheck size={18} style={{ color: 'var(--accent-teal)' }} />
                <span>Recording Metadata & Quality Checks</span>
              </div>

              {rec && quality && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', fontSize: '0.85rem' }}>
                    <div>
                      <span style={{ color: 'var(--text-muted)' }}>Location:</span><br />
                      <strong>{rec.recording_location.replace(/_/g, ' ')}</strong>
                    </div>
                    <div>
                      <span style={{ color: 'var(--text-muted)' }}>Patient ID:</span><br />
                      <strong>{rec.patient_id}</strong>
                    </div>
                    <div>
                      <span style={{ color: 'var(--text-muted)' }}>Native Sampling Rate:</span><br />
                      <strong>{rec.sampling_rate} Hz</strong>
                    </div>
                    <div>
                      <span style={{ color: 'var(--text-muted)' }}>Duration:</span><br />
                      <strong>{rec.duration_seconds} seconds</strong>
                    </div>
                    <div>
                      <span style={{ color: 'var(--text-muted)' }}>Quality Status:</span><br />
                      <span className={`badge ${rec.quality_status === 'acceptable' ? 'badge-green' : 'badge-orange'}`}>
                        {rec.quality_status}
                      </span>
                    </div>
                    <div>
                      <span style={{ color: 'var(--text-muted)' }}>SNR Proxy:</span><br />
                      <strong>{quality.snr_db !== undefined ? `${quality.snr_db} dB` : 'N/A'}</strong>
                    </div>
                  </div>

                  {quality.warnings && quality.warnings.length > 0 && (
                    <div style={{
                      background: '#fff8e1',
                      border: '1px solid #ffe082',
                      padding: '0.6rem',
                      borderRadius: '6px',
                      fontSize: '0.775rem',
                      color: '#b78103'
                    }}>
                      <strong>Signal Quality Warnings:</strong>
                      <ul style={{ paddingLeft: '1.2rem', marginTop: '0.25rem' }}>
                        {quality.warnings.map((w, idx) => (
                          <li key={idx}>{w}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Audio Playback Player */}
                  <div style={{ marginTop: '0.5rem' }}>
                    <div style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-muted)', marginBottom: '0.35rem' }}>
                      Audio Playback:
                    </div>
                    <AudioPlayer src={analysisDetail.audio_stream_url} title={rec.original_filename} />
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Waveform Visualization */}
          <div className="card">
            <div className="card-title">
              <Activity size={18} style={{ color: 'var(--accent-teal)' }} />
              <span>Time-Domain Respiratory Waveform</span>
            </div>
            {analysisDetail.waveform ? (
              <WaveformViewer waveform={analysisDetail.waveform} height={150} />
            ) : (
              <p style={{ color: 'var(--text-muted)' }}>Waveform data not loaded.</p>
            )}
          </div>

          {/* Spectrogram Image Display */}
          <div className="card">
            <div className="card-title">
              <Info size={18} style={{ color: 'var(--accent-teal)' }} />
              <span>Auscultation Mel-Spectrogram (50 Hz - 2000 Hz)</span>
            </div>
            {analysisDetail.spectrogram_url ? (
              <div style={{ textAlign: 'center', background: '#0a192f', padding: '1rem', borderRadius: '8px' }}>
                <img
                  src={analysisDetail.spectrogram_url}
                  alt="Auscultation Spectrogram"
                  style={{ maxWidth: '100%', height: 'auto', borderRadius: '4px' }}
                />
                <div style={{ fontSize: '0.75rem', color: '#94a3b8', marginTop: '0.5rem' }}>
                  Frequency axis highlights 50 - 2000 Hz respiratory frequency band (crackles, wheezes, vesicular sounds).
                </div>
              </div>
            ) : (
              <p style={{ color: 'var(--text-muted)', padding: '1rem 0' }}>
                Spectrogram is generated upon running analysis.
              </p>
            )}
          </div>

          {/* Acoustic Feature Vector Table */}
          {analysis?.features && (
            <div className="card">
              <div className="card-title">
                <span>Extracted Acoustic Feature Vector (36 Dimensions)</span>
              </div>
              <div style={{ maxHeight: '240px', overflowY: 'auto' }} className="table-container">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Feature Name</th>
                      <th>Value</th>
                      <th>Biomedical Relevance</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(analysis.features).map(([name, val]) => (
                      <tr key={name}>
                        <td style={{ fontFamily: 'monospace', fontSize: '0.8rem' }}>{name}</td>
                        <td style={{ fontWeight: 600 }}>{val}</td>
                        <td style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                          {name.includes('mfcc') ? 'Vocal tract / airway shape proxy' :
                           name.includes('centroid') ? 'Spectral brightness / wheeze high pitch marker' :
                           name.includes('bandwidth') ? 'Frequency spread of adventitious sound' :
                           name.includes('rolloff') ? 'High-frequency energy cutoff' :
                           name.includes('zero_crossing') ? 'High-frequency noise & explosive crackle spikes' :
                           'Breath power & respiratory phase envelope'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      ) : (
        <div className="card" style={{ textAlign: 'center', padding: '3.5rem 1rem', color: 'var(--text-muted)' }}>
          <Activity size={36} style={{ margin: '0 auto 0.75rem', color: '#94a3b8' }} />
          <h3>No Recording Loaded for Analysis</h3>
          <p style={{ fontSize: '0.875rem', marginTop: '0.25rem' }}>
            Enter a recording ID above or select a recording from the Lung Map or History page.
          </p>
        </div>
      )}
    </div>
  );
};

