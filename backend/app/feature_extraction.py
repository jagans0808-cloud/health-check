"""
Smart Lung Mapping System - Feature Extraction Module
------------------------------------------------------
Extracts standard acoustic and spectral features for respiratory sound classification.

Features Extracted (Ordered):
1. MFCCs (13 coefficients): Mean and Standard Deviation (26 features)
2. Spectral Centroid: Mean and Standard Deviation (2 features)
3. Spectral Bandwidth: Mean and Standard Deviation (2 features)
4. Spectral Rolloff (85%): Mean and Standard Deviation (2 features)
5. Zero-Crossing Rate (ZCR): Mean and Standard Deviation (2 features)
6. RMS Energy: Mean and Standard Deviation (2 features)
Total Feature Dimension: 36 features

Ensures exact feature ordering between training pipeline and real-time inference.
"""

from typing import Tuple, List, Dict, Any, Optional
import numpy as np
import librosa


# Deterministic, ordered list of feature column names
FEATURE_NAMES: List[str] = (
    [f"mfcc_{i+1}_mean" for i in range(13)] +
    [f"mfcc_{i+1}_std" for i in range(13)] +
    ["spectral_centroid_mean", "spectral_centroid_std"] +
    ["spectral_bandwidth_mean", "spectral_bandwidth_std"] +
    ["spectral_rolloff_mean", "spectral_rolloff_std"] +
    ["zero_crossing_rate_mean", "zero_crossing_rate_std"] +
    ["rms_energy_mean", "rms_energy_std"]
)


def extract_features(
    audio: np.ndarray,
    sr: int = 16000,
    n_mfcc: int = 13,
    n_fft: int = 1024,
    hop_length: int = 512
) -> Tuple[np.ndarray, Dict[str, float]]:
    """
    Extracts structured acoustic feature vector and feature dictionary from an audio signal.

    Args:
        audio: 1D NumPy array representing the preprocessed audio waveform.
        sr: Sampling rate (default 16000 Hz).
        n_mfcc: Number of Mel-Frequency Cepstral Coefficients (default 13).
        n_fft: FFT window size.
        hop_length: FFT hop length.

    Returns:
        (feature_vector: np.ndarray [shape: (36,)], feature_dict: Dict[str, float])
    """
    # Defensive check: ensure minimum signal length for FFT
    if len(audio) < n_fft:
        pad_width = n_fft - len(audio)
        audio = np.pad(audio, (0, pad_width), mode="constant")

    # Clean any NaN or Inf
    audio = np.nan_to_num(audio, nan=0.0, posinf=1.0, neginf=-1.0)

    # 1. Mel-Frequency Cepstral Coefficients (MFCCs)
    mfcc = librosa.feature.mfcc(y=audio, sr=sr, n_mfcc=n_mfcc, n_fft=n_fft, hop_length=hop_length)
    mfcc_mean = np.mean(mfcc, axis=1)
    mfcc_std = np.std(mfcc, axis=1)

    # 2. Spectral Centroid
    cent = librosa.feature.spectral_centroid(y=audio, sr=sr, n_fft=n_fft, hop_length=hop_length)
    cent_mean = float(np.mean(cent))
    cent_std = float(np.std(cent))

    # 3. Spectral Bandwidth
    bw = librosa.feature.spectral_bandwidth(y=audio, sr=sr, n_fft=n_fft, hop_length=hop_length)
    bw_mean = float(np.mean(bw))
    bw_std = float(np.std(bw))

    # 4. Spectral Rolloff (85% energy concentration)
    rolloff = librosa.feature.spectral_rolloff(y=audio, sr=sr, n_fft=n_fft, hop_length=hop_length, roll_percent=0.85)
    rolloff_mean = float(np.mean(rolloff))
    rolloff_std = float(np.std(rolloff))

    # 5. Zero-Crossing Rate
    zcr = librosa.feature.zero_crossing_rate(y=audio, frame_length=n_fft, hop_length=hop_length)
    zcr_mean = float(np.mean(zcr))
    zcr_std = float(np.std(zcr))

    # 6. RMS Energy
    rms = librosa.feature.rms(y=audio, frame_length=n_fft, hop_length=hop_length)
    rms_mean = float(np.mean(rms))
    rms_std = float(np.std(rms))

    # Assemble into ordered list matching FEATURE_NAMES
    features_list: List[float] = []
    
    # MFCC means
    for val in mfcc_mean:
        features_list.append(float(val))
    # MFCC stds
    for val in mfcc_std:
        features_list.append(float(val))
        
    features_list.extend([cent_mean, cent_std])
    features_list.extend([bw_mean, bw_std])
    features_list.extend([rolloff_mean, rolloff_std])
    features_list.extend([zcr_mean, zcr_std])
    features_list.extend([rms_mean, rms_std])

    feature_vector = np.array(features_list, dtype=np.float32)

    # Dictionary representation for database storage and inspectability
    feature_dict = {
        name: round(float(val), 5)
        for name, val in zip(FEATURE_NAMES, features_list)
    }

    return feature_vector, feature_dict


def get_feature_names() -> List[str]:
    """Returns the immutable list of feature names in extraction order."""
    return list(FEATURE_NAMES)

