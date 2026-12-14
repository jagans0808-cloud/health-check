import React, { useRef, useEffect } from 'react';
import { WaveformData } from '../types';

interface WaveformViewerProps {
  waveform: WaveformData;
  height?: number;
}

export const WaveformViewer: React.FC<WaveformViewerProps> = ({ waveform, height = 140 }) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const width = canvas.clientWidth;
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    ctx.scale(dpr, dpr);

    // Dark biomedical oscilloscope background
    ctx.fillStyle = '#0a192f';
    ctx.fillRect(0, 0, width, height);

    // Grid lines
    ctx.strokeStyle = '#1e293b';
    ctx.lineWidth = 1;
    const midY = height / 2;

    // Center baseline
    ctx.beginPath();
    ctx.moveTo(0, midY);
    ctx.lineTo(width, midY);
    ctx.stroke();

    // Secondary horizontal grids
    ctx.beginPath();
    ctx.moveTo(0, height * 0.25);
    ctx.lineTo(width, height * 0.25);
    ctx.moveTo(0, height * 0.75);
    ctx.lineTo(width, height * 0.75);
    ctx.stroke();

    // Waveform plotting
    const { amplitudes } = waveform;
    if (!amplitudes || amplitudes.length === 0) return;

    ctx.strokeStyle = '#00adb5';
    ctx.lineWidth = 1.5;
    ctx.beginPath();

    const step = width / (amplitudes.length - 1);
    const maxAmp = 1.0; // Normalized scale [-1.0, 1.0]

    for (let i = 0; i < amplitudes.length; i++) {
      const x = i * step;
      // Invert Y so positive amplitude goes up
      const y = midY - (amplitudes[i] / maxAmp) * (midY - 8);
      if (i === 0) {
        ctx.moveTo(x, y);
      } else {
        ctx.lineTo(x, y);
      }
    }
    ctx.stroke();
  }, [waveform, height]);

  return (
    <div className="waveform-container">
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', marginBottom: '0.4rem', color: '#94a3b8' }}>
        <span>Acoustic Waveform (Normalized Amplitude: ±1.0)</span>
        <span>Duration: {waveform.duration_seconds}s | {waveform.sampling_rate} Hz</span>
      </div>
      <canvas
        ref={canvasRef}
        style={{ width: '100%', height: `${height}px`, display: 'block', borderRadius: '4px' }}
      />
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.7rem', marginTop: '0.3rem', color: '#64748b' }}>
        <span>0.00s</span>
        <span>{(waveform.duration_seconds / 2).toFixed(2)}s</span>
        <span>{waveform.duration_seconds.toFixed(2)}s</span>
      </div>
    </div>
  );
};

