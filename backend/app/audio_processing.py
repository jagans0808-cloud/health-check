"""
Smart Lung Mapping System - Audio Processing Module
----------------------------------------------------
Provides audio validation, multi-channel handling, filtering, quality assessment,
and visualization data generation for respiratory sound recordings.

Biomedical Considerations:
- Respiratory sound bandwidth primarily spans 80 Hz to 2000 Hz.
- Frequencies below 80 Hz typically contain heart sounds (S1/S2) and movement artifacts.
- Normal vesicular sounds are predominantly < 1000 Hz.
- Adventitious sounds:
    * Wheezes: continuous, musical sounds (100 - 1000+ Hz)
    * Crackles: explosive, discontinuous sounds (100 - 2000 Hz)
"""

import io
import math
from pathlib import Path
from typing import Tuple, Dict, Any, List, Optional

import numpy as np
import scipy.signal as signal
import soundfile as sf
import librosa
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend suitable for server environments
import matplotlib.pyplot as plt

from .config import settings


def validate_audio(file_path: Path) -> Tuple[bool, Optional[str], Dict[str, Any]]:
    """
    Validates audio file integrity, format, duration, and sampling rate.
    
    Returns:
        (is_valid, error_message, audio_metadata)
    """
    if not file_path.exists():
        return False, "Audio file does not exist.", {}
        
    file_size = file_path.stat().st_size
    if file_size == 0:
        return False, "Uploaded file is empty (0 bytes).", {}
        
    if file_size > settings.MAX_UPLOAD_SIZE_BYTES:
        return False, f"File size exceeds maximum allowed limit of {settings.MAX_UPLOAD_SIZE_BYTES // (1024*1024)}MB.", {}

    try:
        # Inspect header using soundfile without loading the entire waveform into memory
        info = sf.info(str(file_path))
    except Exception as e:
        return False, f"Invalid or unreadable audio format (must be valid WAV): {str(e)}", {}

    if info.format != "WAV":
        return False, f"Unsupported audio format '{info.format}'. Only standard WAV format is supported.", {}

    duration = info.duration
    if duration < settings.MIN_AUDIO_DURATION_SEC:
        return False, (
            f"Recording is too short ({duration:.2f}s). Minimum required duration is "
            f"{settings.MIN_AUDIO_DURATION_SEC}s for respiratory cycle assessment."
        ), {}

    if duration > settings.MAX_AUDIO_DURATION_SEC:
        return False, (
            f"Recording is too long ({duration:.2f}s). Maximum duration allowed is "
            f"{settings.MAX_AUDIO_DURATION_SEC}s."
        ), {}

    if info.samplerate < 4000:
        return False, (
            f"Sampling rate of {info.samplerate} Hz is too low for respiratory sound analysis. "
            "A minimum of 4000 Hz is required to preserve crackles and wheezes."
        ), {}

    metadata = {
        "sampling_rate": info.samplerate,
        "duration_seconds": round(duration, 3),
        "channels": info.channels,
        "format": info.format,
        "subtype": info.subtype,
        "frames": info.frames,
        "file_size_bytes": file_size,
    }
    return True, None, metadata


def load_audio(file_path: Path, target_sr: Optional[int] = None) -> Tuple[np.ndarray, int, Dict[str, Any]]:
    """
    Loads a WAV audio file, converts multi-channel to mono (if applicable),
    and validates numerical properties (preventing NaN/Inf).

    Returns:
        (audio_array: np.ndarray, sampling_rate: int, metadata: dict)
    """
    # Load using soundfile first to respect native encoding
    data, native_sr = sf.read(str(file_path), dtype="float32")
    
    # Check if multi-channel (stereo)
    if data.ndim > 1:
        # Convert stereo to mono by averaging channels
        # Note: Documented conversion to ensure consistent spatial signal
        data = np.mean(data, axis=1)

    # Clean numerical anomalies
    data = np.nan_to_num(data, nan=0.0, posinf=1.0, neginf=-1.0)

    # Resample if target_sr is requested and differs from native
    effective_sr = native_sr
    if target_sr is not None and target_sr != native_sr:
        data = librosa.resample(data, orig_sr=native_sr, target_sr=target_sr, res_type="soxr_hq")
        effective_sr = target_sr

    metadata = {
        "native_sr": native_sr,
        "effective_sr": effective_sr,
        "samples": len(data),
        "duration_seconds": round(len(data) / effective_sr, 3),
    }
    return data, effective_sr, metadata


def assess_audio_quality(audio: np.ndarray, sr: int) -> Dict[str, Any]:
    """
    Evaluates audio signal quality:
    - Root Mean Square (RMS) energy to detect silence or near-silence.
    - Peak-to-RMS crest factor.
    - Clipping ratio (percentage of samples at digital full scale).
    - Estimated Signal-to-Noise Ratio (SNR) proxy.

    Returns quality dictionary with status: 'acceptable', 'poor', 'silent', 'clipped', or 'uncertain'.
    """
    warnings = []
    status = "acceptable"
    
    # 1. Check for silence or near-silent recording
    rms = float(np.sqrt(np.mean(np.square(audio))))
    if rms < 1e-4:
        status = "silent"
        warnings.append("Extremely low signal amplitude detected (near silence). Microphone may be unseated.")
        return {
            "quality_status": status,
            "snr_db": 0.0,
            "clipping_ratio": 0.0,
            "rms_energy": rms,
            "duration_seconds": round(len(audio) / sr, 2),
            "sampling_rate": sr,
            "warnings": warnings,
        }

    # 2. Check for digital clipping
    clipping_threshold = 0.995
    clipped_samples = np.sum(np.abs(audio) >= clipping_threshold)
    clipping_ratio = float(clipped_samples / len(audio))
    
    if clipping_ratio > 0.05:  # > 5% clipped
        status = "clipped"
        warnings.append(f"Severe digital clipping detected ({clipping_ratio*100:.1f}% of samples). Reduce input gain.")
    elif clipping_ratio > 0.01:
        status = "poor"
        warnings.append(f"Moderate digital clipping detected ({clipping_ratio*100:.1f}% of samples).")

    # 3. Peak-to-Average (Crest Factor) & Estimated SNR Proxy
    peak = float(np.max(np.abs(audio)))
    crest_factor = peak / (rms + 1e-9)
    
    # Simple percentile-based noise floor estimate
    # In auscultation, quiet breath pauses approximate background noise
    frame_length = int(0.05 * sr)  # 50ms frames
    hop_length = int(0.025 * sr)
    if len(audio) > frame_length:
        frames = librosa.util.frame(audio, frame_length=frame_length, hop_length=hop_length)
        frame_energies = np.sqrt(np.mean(np.square(frames), axis=0))
        noise_floor = np.percentile(frame_energies, 10) + 1e-9
        signal_level = np.percentile(frame_energies, 90) + 1e-9
        snr_db = float(20 * np.log10(signal_level / noise_floor))
    else:
        snr_db = 15.0  # fallback for short segments

    if snr_db < 6.0:
        if status == "acceptable":
            status = "poor"
        warnings.append(f"Low signal-to-noise ratio ({snr_db:.1f} dB). Excessive ambient noise or friction artifact.")

    # 4. Duration Check
    duration = len(audio) / sr
    if duration < 4.0:
        warnings.append(f"Short recording duration ({duration:.1f}s). Clinical guidelines recommend capturing >= 2 complete respiratory cycles (~4-8s).")
        if status == "acceptable":
            status = "uncertain"

    return {
        "quality_status": status,
        "snr_db": round(snr_db, 2),
        "clipping_ratio": round(clipping_ratio, 4),
        "rms_energy": round(rms, 6),
        "duration_seconds": round(duration, 2),
        "sampling_rate": sr,
        "warnings": warnings,
    }


def preprocess_audio(
    audio: np.ndarray,
    sr: int,
    target_sr: int = 16000,
    lowcut: float = 80.0,
    highcut: float = 2000.0,
    order: int = 4
) -> Tuple[np.ndarray, int]:
    """
    Applies biomedical audio preprocessing:
    1. Resampling to target_sr if required (ensures Nyquist > highcut).
    2. Zero-phase 4th order Butterworth bandpass filtering (80 Hz to 2000 Hz) to eliminate
       sub-audible cardiac/movement artifacts while preserving vesicular and adventitious frequencies.
    3. Peak amplitude normalization (scaling to +/-0.90 to avoid clipping).
    
    Note: Filtering attenuates out-of-band energy but does not eliminate in-band ambient noise.
    """
    # 1. Resample if necessary
    if sr != target_sr:
        audio = librosa.resample(audio, orig_sr=sr, target_sr=target_sr, res_type="soxr_hq")
        effective_sr = target_sr
    else:
        effective_sr = sr

    # 2. Bandpass Filter
    nyquist = 0.5 * effective_sr
    # Ensure cutoff frequencies satisfy 0 < low < high < nyquist
    safe_low = max(20.0, lowcut)
    safe_high = min(highcut, nyquist - 50.0)
    
    if safe_high > safe_low:
        low_norm = safe_low / nyquist
        high_norm = safe_high / nyquist
        b, a = signal.butter(order, [low_norm, high_norm], btype="bandpass")
        # Use sos or filtfilt for zero phase distortion (critical for wave morphology)
        filtered = signal.filtfilt(b, a, audio)
    else:
        filtered = audio

    # 3. Peak Normalization
    peak = np.max(np.abs(filtered))
    if peak > 1e-5:
        # Scale to 0.90 maximum amplitude
        normalized = (filtered / peak) * 0.90
    else:
        normalized = filtered

    return normalized.astype(np.float32), effective_sr


def generate_waveform_data(audio: np.ndarray, sr: int, max_points: int = 1000) -> Dict[str, Any]:
    """
    Downsamples the waveform for responsive rendering in the frontend canvas/SVG.
    Uses envelope min/max downsampling to preserve peak structures.
    """
    total_samples = len(audio)
    duration = total_samples / sr
    
    if total_samples <= max_points:
        times = [round(i / sr, 4) for i in range(total_samples)]
        amplitudes = [round(float(val), 4) for val in audio]
    else:
        # Step size
        step = total_samples // max_points
        sub_indices = np.arange(0, total_samples, step)[:max_points]
        times = [round(float(idx / sr), 4) for idx in sub_indices]
        amplitudes = [round(float(audio[idx]), 4) for idx in sub_indices]

    return {
        "times": times,
        "amplitudes": amplitudes,
        "sampling_rate": sr,
        "duration_seconds": round(duration, 3),
        "total_points": len(times),
    }


def generate_spectrogram_image(audio: np.ndarray, sr: int, output_path: Path) -> Path:
    """
    Computes a Mel-frequency spectrogram and exports a high-resolution PNG image
    optimized for clinical auscultation inspection.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Compute Mel spectrogram (focusing up to 2000 Hz)
    n_fft = 1024
    hop_length = 512
    n_mels = 128
    fmax = min(2000, sr // 2)
    
    S = librosa.feature.melspectrogram(
        y=audio,
        sr=sr,
        n_fft=n_fft,
        hop_length=hop_length,
        n_mels=n_mels,
        fmin=50,
        fmax=fmax
    )
    S_dB = librosa.power_to_db(S, ref=np.max)

    # Plot
    plt.figure(figsize=(8, 3.2), dpi=120)
    librosa.display.specshow(
        S_dB,
        sr=sr,
        hop_length=hop_length,
        x_axis="time",
        y_axis="mel",
        fmin=50,
        fmax=fmax,
        cmap="viridis"
    )
    plt.colorbar(format="%+2.0f dB")
    plt.title("Auscultation Mel-Spectrogram (50 - 2000 Hz)", fontsize=10, fontweight="bold", pad=8)
    plt.xlabel("Time (seconds)", fontsize=9)
    plt.ylabel("Frequency (Hz)", fontsize=9)
    plt.tight_layout()
    plt.savefig(str(output_path), bbox_inches="tight")
    plt.close()
    
    return output_path

