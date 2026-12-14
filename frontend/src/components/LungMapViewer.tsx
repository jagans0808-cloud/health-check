import React, { useState } from 'react';
import { LungMapZone } from '../types';
import { AudioPlayer } from './AudioPlayer';
import { AlertCircle, CheckCircle, Clock, Volume2, ShieldAlert } from 'lucide-react';

interface LungMapViewerProps {
  zones: LungMapZone[];
  onSelectZone?: (zone: LungMapZone) => void;
  onNavigateToAnalysis?: (recordingId: string) => void;
  onNavigateToRecord?: (locationId: string) => void;
}

export const LungMapViewer: React.FC<LungMapViewerProps> = ({
  zones,
  onSelectZone,
  onNavigateToAnalysis,
  onNavigateToRecord
}) => {
  const [selectedZoneId, setSelectedZoneId] = useState<string | null>(
    zones.length > 0 ? zones[0].location_id : null
  );

  const zonesMap = new Map<string, LungMapZone>();
  zones.forEach((z) => zonesMap.set(z.location_id, z));

  const selectedZone = selectedZoneId ? zonesMap.get(selectedZoneId) : null;

  const getColorHex = (colorCode: string) => {
    switch (colorCode) {
      case 'green': return '#10b981';
      case 'orange': return '#f59e0b';
      case 'red': return '#ef4444';
      case 'grey':
      default: return '#94a3b8';
    }
  };

  const handleZoneClick = (locId: string) => {
    setSelectedZoneId(locId);
    const z = zonesMap.get(locId);
    if (z && onSelectZone) onSelectZone(z);
  };

  // Node renderer for the anatomical SVG
  const renderSiteCircle = (locId: string, cx: number, cy: number, label: string) => {
    const zone = zonesMap.get(locId);
    const color = getColorHex(zone?.color_code || 'grey');
    const isSelected = selectedZoneId === locId;
    const hasRec = zone?.has_recording;

    return (
      <g
        className="lung-zone-node"
        onClick={() => handleZoneClick(locId)}
        style={{ cursor: 'pointer' }}
      >
        {/* Outer glowing halo when selected */}
        {isSelected && (
          <circle cx={cx} cy={cy} r={22} fill="none" stroke="#00adb5" strokeWidth={3} strokeDasharray="3,3" />
        )}
        {/* Auscultation target node */}
        <circle
          cx={cx}
          cy={cy}
          r={16}
          fill={color}
          stroke="#ffffff"
          strokeWidth={2.5}
          filter="drop-shadow(0px 2px 4px rgba(0,0,0,0.15))"
        />
        {/* Label */}
        <text
          x={cx}
          y={cy + 4}
          textAnchor="middle"
          fill="#ffffff"
          fontSize="9px"
          fontWeight="700"
          pointerEvents="none"
        >
          {label}
        </text>
        {!hasRec && (
          <line
            x1={cx - 10}
            y1={cy + 10}
            x2={cx + 10}
            y2={cy - 10}
            stroke="#475569"
            strokeWidth={1.5}
          />
        )}
      </g>
    );
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      {/* Disclaimer Banner */}
      <div className="disclaimer-banner">
        <ShieldAlert size={18} style={{ flexShrink: 0, marginTop: '2px' }} />
        <div>
          <strong>Biomedical Auscultation Protocol Notice:</strong> This interactive map displays site-specific
          acoustic features from recording sessions. Colors indicate model classification categories and quality flags.
          They do NOT represent clinically validated diagnostic severity. Contralateral differences require physician evaluation.
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '1.5rem' }}>
        {/* Left Column: Anatomical Lung Diagrams */}
        <div className="card">
          <div className="card-title">
            <span>Anatomical Thoracic Auscultation Map</span>
          </div>

          <div className="lung-diagram-container">
            {/* ANTERIOR VIEW */}
            <div className="lung-view-box">
              <div className="lung-view-title">Anterior (Front View)</div>
              <svg viewBox="0 0 280 260" className="lung-svg">
                {/* Thoracic ribcage and lung contour background */}
                <path
                  d="M140 25 C100 25, 45 60, 45 130 C45 180, 75 220, 130 230 C135 230, 140 215, 140 200 Z"
                  fill="#f1f5f9"
                  stroke="#cbd5e1"
                  strokeWidth="2"
                />
                <path
                  d="M140 25 C180 25, 235 60, 235 130 C235 180, 205 220, 150 230 C145 230, 140 215, 140 200 Z"
                  fill="#f1f5f9"
                  stroke="#cbd5e1"
                  strokeWidth="2"
                />
                {/* Trachea & Bronchi */}
                <path d="M140 10 L140 55 M140 55 L115 80 M140 55 L165 80" stroke="#94a3b8" strokeWidth="3" fill="none" />
                
                {/* Anatomical Orientation Marker */}
                <text x="35" y="248" fontSize="8px" fill="#94a3b8" fontWeight="600">Patient Right</text>
                <text x="185" y="248" fontSize="8px" fill="#94a3b8" fontWeight="600">Patient Left</text>

                {/* Anterior Zones */}
                {/* Patient Right is viewer Left in anterior view */}
                {renderSiteCircle('right_upper_anterior', 95, 80, 'RUA')}
                {renderSiteCircle('left_upper_anterior', 185, 80, 'LUA')}
                {renderSiteCircle('right_lower_anterior', 95, 160, 'RLA')}
                {renderSiteCircle('left_lower_anterior', 185, 160, 'LLA')}
              </svg>
            </div>

            {/* POSTERIOR VIEW */}
            <div className="lung-view-box">
              <div className="lung-view-title">Posterior (Back View)</div>
              <svg viewBox="0 0 280 260" className="lung-svg">
                {/* Posterior Thorax contour */}
                <path
                  d="M140 25 C100 25, 45 60, 45 130 C45 180, 75 220, 130 230 C135 230, 140 215, 140 200 Z"
                  fill="#f1f5f9"
                  stroke="#cbd5e1"
                  strokeWidth="2"
                />
                <path
                  d="M140 25 C180 25, 235 60, 235 130 C235 180, 205 220, 150 230 C145 230, 140 215, 140 200 Z"
                  fill="#f1f5f9"
                  stroke="#cbd5e1"
                  strokeWidth="2"
                />
                {/* Vertebral Column (Spine) indicator */}
                <line x1="140" y1="15" x2="140" y2="235" stroke="#94a3b8" strokeWidth="2.5" strokeDasharray="4,4" />

                {/* Anatomical Orientation Marker */}
                <text x="35" y="248" fontSize="8px" fill="#94a3b8" fontWeight="600">Patient Left</text>
                <text x="185" y="248" fontSize="8px" fill="#94a3b8" fontWeight="600">Patient Right</text>

                {/* Posterior Zones */}
                {/* Patient Left is viewer Left in posterior view */}
                {renderSiteCircle('left_upper_posterior', 95, 80, 'LUP')}
                {renderSiteCircle('right_upper_posterior', 185, 80, 'RUP')}
                {renderSiteCircle('left_lower_posterior', 95, 160, 'LLP')}
                {renderSiteCircle('right_lower_posterior', 185, 160, 'RLP')}
              </svg>
            </div>
          </div>

          {/* Color Legend */}
          <div className="legend-list">
            <div className="legend-item">
              <span className="legend-pill green" />
              <span>Normal vesicular pattern</span>
            </div>
            <div className="legend-item">
              <span className="legend-pill orange" />
              <span>Possible abnormal (crackles / wheezes)</span>
            </div>
            <div className="legend-item">
              <span className="legend-pill red" />
              <span>High-priority review (combined sounds)</span>
            </div>
            <div className="legend-item">
              <span className="legend-pill grey" />
              <span>Missing recording, poor quality, or uncertain</span>
            </div>
          </div>
        </div>

        {/* Right Column: Zone Inspection Detail Card */}
        <div className="card">
          <div className="card-title">
            <span>Location Auscultation Details</span>
          </div>

          {selectedZone ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <h3 style={{ fontSize: '1.15rem', color: 'var(--primary-dark)', fontWeight: 700 }}>
                    {selectedZone.name}
                  </h3>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    {selectedZone.side.toUpperCase()} SIDE • {selectedZone.view.toUpperCase()} VIEW • {selectedZone.zone.toUpperCase()} ZONE
                  </div>
                </div>
                <span className={`badge badge-${selectedZone.color_code}`}>
                  {selectedZone.predicted_category || 'Unclassified'}
                </span>
              </div>

              {selectedZone.has_recording ? (
                <>
                  <div className="card" style={{ background: '#f8fafc', padding: '0.85rem' }}>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.6rem', fontSize: '0.825rem' }}>
                      <div>
                        <span style={{ color: 'var(--text-muted)' }}>Recording ID:</span>{' '}
                        <strong>{selectedZone.recording_id}</strong>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-muted)' }}>Quality Status:</span>{' '}
                        <strong style={{ textTransform: 'capitalize' }}>{selectedZone.quality_status}</strong>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-muted)' }}>Model Score:</span>{' '}
                        <strong>
                          {selectedZone.confidence_score !== null && selectedZone.confidence_score !== undefined
                            ? `${(selectedZone.confidence_score * 100).toFixed(1)}%`
                            : 'Uncalibrated / Unavailable'}
                        </strong>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-muted)' }}>Review Flag:</span>{' '}
                        <strong style={{ textTransform: 'capitalize' }}>{selectedZone.review_priority || 'None'}</strong>
                      </div>
                    </div>
                  </div>

                  {/* Playback Control */}
                  {selectedZone.audio_stream_url && (
                    <div>
                      <div style={{ fontSize: '0.8rem', fontWeight: 600, marginBottom: '0.4rem', color: 'var(--text-muted)' }}>
                        Acoustic Playback:
                      </div>
                      <AudioPlayer
                        src={selectedZone.audio_stream_url}
                        title={`Recording: ${selectedZone.recording_id}`}
                      />
                    </div>
                  )}

                  {/* Action buttons */}
                  {selectedZone.recording_id && onNavigateToAnalysis && (
                    <button
                      className="btn btn-primary"
                      onClick={() => onNavigateToAnalysis(selectedZone.recording_id!)}
                      style={{ marginTop: '0.5rem' }}
                    >
                      Open Full Acoustic & Spectral Analysis
                    </button>
                  )}
                </>
              ) : (
                <div style={{
                  padding: '2.5rem 1rem',
                  textAlign: 'center',
                  background: '#f8fafc',
                  borderRadius: '8px',
                  color: 'var(--text-muted)'
                }}>
                  <AlertCircle size={32} style={{ margin: '0 auto 0.5rem', color: '#94a3b8' }} />
                  <p style={{ fontWeight: 600, fontSize: '0.9rem' }}>No recording at this location</p>
                  <p style={{ fontSize: '0.8rem', marginTop: '0.2rem' }}>
                    Missing locations are strictly kept unclassified. Auscultate and upload a WAV file to analyze this zone.
                  </p>
                  {onNavigateToRecord && (
                    <button
                      className="btn btn-primary btn-sm"
                      style={{ marginTop: '0.85rem' }}
                      onClick={() => onNavigateToRecord(selectedZone.location_id)}
                    >
                      Record / Upload for this Zone
                    </button>
                  )}
                </div>
              )}
            </div>
          ) : (
            <p style={{ color: 'var(--text-muted)', fontSize: '0.875rem' }}>
              Click any anatomical marker on the lung map to inspect its recording.
            </p>
          )}
        </div>
      </div>
    </div>
  );
};

