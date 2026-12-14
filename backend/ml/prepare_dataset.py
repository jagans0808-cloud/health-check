"""
Smart Lung Mapping System - Respiratory Dataset Preparation Pipeline
--------------------------------------------------------------------
Scans, validates, conditions, and extracts 36-D acoustic features from the 
336 respiratory auscultation recordings.

Ground Truth Sound Mapping:
- 'N'                         -> 'normal'
- 'E W', 'I E W'              -> 'wheezes'
- 'Crep', 'C', 'I C'          -> 'crackles'
- 'I C E W'                   -> 'combined_crackles_wheezes'
- 'I C B', 'Bronchial', other -> 'review' (ambiguous/unsupported; excluded from training)

Signal Processing & Feature Extraction:
- Monophonic audio conversion
- Resampling to 16,000 Hz
- 4th-order Butterworth bandpass filtering (80 Hz to 2000 Hz)
- Zero-phase filtering with peak normalization
- Quality inspection (RMS energy, digital clipping, SNR proxy)
- Exactly 36 acoustic features (13 MFCC means, 13 MFCC stds, Spectral Centroid,
  Bandwidth, Rolloff, ZCR, RMS energy means & stds)

Outputs generated in backend/data/processed/:
- metadata.csv
- dataset_summary.json
- features_36.csv
- features_dataset.joblib
"""

import os
import sys
import json
import csv
from pathlib import Path
from typing import List, Dict, Any, Tuple
from collections import Counter
import joblib
import numpy as np
import soundfile as sf

# Add backend directory to sys.path
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.audio_processing import preprocess_audio, load_audio, assess_audio_quality, validate_audio
from app.feature_extraction import extract_features, get_feature_names, FEATURE_NAMES

# Directory paths
TRAINING_AUDIO_DIR = settings.DATA_DIR / "training_audio"
FALLBACK_AUDIO_DIR = BACKEND_DIR / "audio recording"
PROCESSED_DIR = settings.PROCESSED_DIR

# Label Mapping Dictionary
SOUND_LABEL_MAP: Dict[str, str] = {
    "N": "normal",
    "E W": "wheezes",
    "I E W": "wheezes",
    "Crep": "crackles",
    "C": "crackles",
    "I C": "crackles",
    "I C E W": "combined_crackles_wheezes",
}

# Anatomical Location Mapping Dictionary
LOCATION_MAP: Dict[str, Dict[str, str]] = {
    "P R L": {"id": "right_lower_posterior", "name": "Right Lower Posterior (RLP)", "zone": "lower", "view": "posterior", "side": "right"},
    "P R M": {"id": "right_middle_posterior", "name": "Right Middle Posterior (RMP)", "zone": "middle", "view": "posterior", "side": "right"},
    "P L L": {"id": "left_lower_posterior", "name": "Left Lower Posterior (LLP)", "zone": "lower", "view": "posterior", "side": "left"},
    "P R U": {"id": "right_upper_posterior", "name": "Right Upper Posterior (RUP)", "zone": "upper", "view": "posterior", "side": "right"},
    "P L M": {"id": "left_middle_posterior", "name": "Left Middle Posterior (LMP)", "zone": "middle", "view": "posterior", "side": "left"},
    "P L U": {"id": "left_upper_posterior", "name": "Left Upper Posterior (LUP)", "zone": "upper", "view": "posterior", "side": "left"},
    "A R U": {"id": "right_upper_anterior", "name": "Right Upper Anterior (RUA)", "zone": "upper", "view": "anterior", "side": "right"},
    "A R M": {"id": "right_middle_anterior", "name": "Right Middle Anterior (RMA)", "zone": "middle", "view": "anterior", "side": "right"},
    "A R L": {"id": "right_lower_anterior", "name": "Right Lower Anterior (RLA)", "zone": "lower", "view": "anterior", "side": "right"},
    "P L R": {"id": "left_lower_posterior", "name": "Posterior Left Regional", "zone": "lower", "view": "posterior", "side": "left"},
    "P L L R": {"id": "left_lower_posterior", "name": "Posterior Left Lower Regional", "zone": "lower", "view": "posterior", "side": "left"},
    "A L U": {"id": "left_upper_anterior", "name": "Left Upper Anterior (LUA)", "zone": "upper", "view": "anterior", "side": "left"},
    "A U R": {"id": "right_upper_anterior", "name": "Anterior Upper Right (RUA)", "zone": "upper", "view": "anterior", "side": "right"},
    "P": {"id": "posterior_general", "name": "Posterior General", "zone": "general", "view": "posterior", "side": "bilateral"},
}


def parse_filename_metadata(filename: str) -> Dict[str, Any]:
    """
    Parses metadata components from filename:
    Format: [PatientID]_[Disease],[SoundLabel],[Location],[Age],[Sex].wav
    Example: BP1_Asthma,I E W,P L L,70,M.wav
    """
    stem = Path(filename).stem
    parts = [p.strip() for p in stem.split(",")]
    
    if len(parts) < 5:
        return {
            "is_valid_format": False,
            "error": f"Filename '{filename}' has fewer than 5 comma-separated components."
        }
        
    rec_disease = parts[0]
    raw_sound = parts[1]
    raw_location = parts[2]
    raw_age = parts[3]
    raw_sex = parts[4]
    
    # Split patient ID and clinical disease tag
    if "_" in rec_disease:
        patient_id, disease = rec_disease.split("_", 1)
    else:
        patient_id = rec_disease
        disease = "Unknown"
        
    patient_id = patient_id.strip()
    disease = disease.strip()
    
    # Map sound label
    target_label = SOUND_LABEL_MAP.get(raw_sound, "review")
    is_trainable = target_label != "review"
    
    # Map anatomical location
    loc_info = LOCATION_MAP.get(raw_location, {
        "id": "unspecified", "name": f"Unspecified ({raw_location})", "zone": "unspecified", "view": "unspecified", "side": "unspecified"
    })
    
    # Parse Age
    try:
        age = int(raw_age)
    except ValueError:
        age = None
        
    return {
        "is_valid_format": True,
        "filename": filename,
        "patient_id": patient_id,
        "disease": disease,
        "raw_sound_label": raw_sound,
        "target_label": target_label,
        "is_trainable": is_trainable,
        "raw_location": raw_location,
        "location_id": loc_info["id"],
        "location_name": loc_info["name"],
        "age": age,
        "sex": raw_sex.upper() if raw_sex else "UNKNOWN"
    }


def prepare_dataset(audio_dir: Path = TRAINING_AUDIO_DIR) -> Dict[str, Any]:
    """
    Scans, preprocesses, and extracts 36 features for all recordings.
    """
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    
    # Check directory
    if not audio_dir.exists() or len(list(audio_dir.glob("*.wav"))) == 0:
        if FALLBACK_AUDIO_DIR.exists() and len(list(FALLBACK_AUDIO_DIR.glob("*.wav"))) > 0:
            print(f"[Dataset Preparation] Using fallback audio directory: {FALLBACK_AUDIO_DIR}")
            audio_dir = FALLBACK_AUDIO_DIR
        else:
            raise FileNotFoundError(f"No audio recordings found in {audio_dir} or {FALLBACK_AUDIO_DIR}")

    wav_files = sorted(list(audio_dir.glob("*.wav")))
    print(f"\n=======================================================")
    print(f"SMART LUNG MAPPING SYSTEM - DATASET PREPARATION")
    print(f"=======================================================")
    print(f"Target Audio Directory: {audio_dir}")
    print(f"Total Audio Files Discovered: {len(wav_files)}")

    metadata_records: List[Dict[str, Any]] = []
    features_list: List[np.ndarray] = []
    valid_pids: List[str] = []
    valid_labels: List[str] = []
    feature_rows_for_csv: List[Dict[str, Any]] = []
    
    sound_class_counter = Counter()
    unsupported_counter = Counter()
    quality_status_counter = Counter()
    disease_counter = Counter()
    skipped_files: List[Dict[str, str]] = []

    for idx, fpath in enumerate(wav_files, start=1):
        fname = fpath.name
        parsed = parse_filename_metadata(fname)
        
        if not parsed["is_valid_format"]:
            skipped_files.append({"filename": fname, "reason": parsed["error"]})
            continue

        # 1. WAV Validation
        is_valid, val_err, val_meta = validate_audio(fpath)
        if not is_valid:
            skipped_files.append({"filename": fname, "reason": f"Audio validation error: {val_err}"})
            continue

        # 2. Audio Loading & Resampling to 16,000 Hz
        try:
            raw_audio, sr, load_meta = load_audio(fpath, target_sr=16000)
        except Exception as e:
            skipped_files.append({"filename": fname, "reason": f"Audio load failure: {e}"})
            continue

        # 3. Audio Quality Assessment
        quality = assess_audio_quality(raw_audio, sr)
        quality_status_counter[quality["quality_status"]] += 1

        # 4. Signal Conditioning: 4th order Butterworth bandpass (80 - 2000 Hz)
        try:
            processed_audio, proc_sr = preprocess_audio(
                raw_audio,
                sr=sr,
                target_sr=16000,
                lowcut=settings.FILTER_LOWCUT,
                highcut=settings.FILTER_HIGHCUT,
                order=settings.FILTER_ORDER
            )
        except Exception as e:
            skipped_files.append({"filename": fname, "reason": f"Preprocessing error: {e}"})
            continue

        # 5. Acoustic Feature Extraction (Strictly 36 Features)
        try:
            feat_vec, feat_dict = extract_features(processed_audio, sr=proc_sr)
            assert len(feat_vec) == 36, f"Feature vector dimension {len(feat_vec)} != 36"
        except Exception as e:
            skipped_files.append({"filename": fname, "reason": f"Feature extraction error: {e}"})
            continue

        target_lbl = parsed["target_label"]
        disease_counter[parsed["disease"]] += 1

        # Track labels
        if parsed["is_trainable"]:
            sound_class_counter[target_lbl] += 1
            features_list.append(feat_vec)
            valid_pids.append(parsed["patient_id"])
            valid_labels.append(target_lbl)
        else:
            unsupported_counter[parsed["raw_sound_label"]] += 1

        # Build full record for metadata.csv
        record = {
            "filename": fname,
            "patient_id": parsed["patient_id"],
            "disease": parsed["disease"],
            "raw_sound_label": parsed["raw_sound_label"],
            "target_label": target_lbl,
            "is_trainable": parsed["is_trainable"],
            "location_code": parsed["raw_location"],
            "location_id": parsed["location_id"],
            "location_name": parsed["location_name"],
            "age": parsed["age"] if parsed["age"] is not None else "",
            "sex": parsed["sex"],
            "duration_seconds": load_meta["duration_seconds"],
            "native_sr": load_meta["native_sr"],
            "processed_sr": proc_sr,
            "quality_status": quality["quality_status"],
            "snr_db": quality["snr_db"],
            "rms_energy": quality["rms_energy"],
            "clipping_ratio": quality["clipping_ratio"]
        }
        metadata_records.append(record)

        # Build row for features_36.csv (features + targets, NO patient demographics as model features)
        csv_row = {
            "filename": fname,
            "patient_id": parsed["patient_id"],
            "target_label": target_lbl,
            "is_trainable": parsed["is_trainable"],
        }
        csv_row.update(feat_dict)
        feature_rows_for_csv.append(csv_row)

        if idx % 50 == 0 or idx == len(wav_files):
            print(f"Processed [{idx:3d}/{len(wav_files):3d}] audio recordings...")

    # Save metadata.csv using standard csv.DictWriter
    metadata_csv_path = PROCESSED_DIR / "metadata.csv"
    if metadata_records:
        with open(metadata_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(metadata_records[0].keys()))
            writer.writeheader()
            writer.writerows(metadata_records)
    print(f"\n[Saved] Dataset metadata exported to: {metadata_csv_path}")

    # Save features_36.csv using standard csv.DictWriter
    features_csv_path = PROCESSED_DIR / "features_36.csv"
    if feature_rows_for_csv:
        with open(features_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(feature_rows_for_csv[0].keys()))
            writer.writeheader()
            writer.writerows(feature_rows_for_csv)
    print(f"[Saved] 36-D Features table exported to: {features_csv_path}")

    # Save features_dataset.joblib (for train_model.py)
    X = np.array(features_list, dtype=np.float32)
    y = np.array(valid_labels, dtype=object)
    pids = np.array(valid_pids, dtype=object)
    unique_classes = sorted(list(set(valid_labels)))

    joblib_payload = {
        "X": X,
        "y": y,
        "patient_ids": pids,
        "feature_names": FEATURE_NAMES,
        "classes": unique_classes,
        "total_trainable_samples": len(X),
        "feature_dim": 36
    }
    
    joblib_path = PROCESSED_DIR / "features_dataset.joblib"
    joblib.dump(joblib_payload, joblib_path)
    
    # Also maintain alias icbhi_features.joblib for backwards compatibility
    legacy_joblib_path = PROCESSED_DIR / "icbhi_features.joblib"
    joblib.dump(joblib_payload, legacy_joblib_path)
    print(f"[Saved] Serialized features dataset: {joblib_path}")

    # Generate dataset summary
    summary = {
        "total_files_scanned": len(wav_files),
        "total_valid_recordings": len(metadata_records),
        "total_trainable_samples": len(X),
        "total_review_samples": sum(unsupported_counter.values()),
        "skipped_files_count": len(skipped_files),
        "feature_dimension": 36,
        "feature_names": FEATURE_NAMES,
        "trainable_sound_classes": dict(sound_class_counter),
        "unsupported_review_labels": dict(unsupported_counter),
        "quality_distribution": dict(quality_status_counter),
        "clinical_conditions": dict(disease_counter),
        "skipped_files": skipped_files
    }

    summary_json_path = PROCESSED_DIR / "dataset_summary.json"
    with open(summary_json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"[Saved] Dataset summary exported to: {summary_json_path}")

    print("\n" + "="*55)
    print("DATASET PREPARATION COMPLETE")
    print("="*55)
    print(f"Total Audio Files:            {len(wav_files)}")
    print(f"Trainable Recordings:         {len(X)} samples")
    print(f"Review/Excluded Recordings:   {sum(unsupported_counter.values())} samples")
    print(f"Skipped / Corrupt Files:      {len(skipped_files)}")
    print(f"\nTrainable Class Distribution (4-Class):")
    for cls_name, count in sound_class_counter.items():
        print(f"  - {cls_name:<26}: {count:3d} ({count/len(X)*100:5.1f}%)")
    print(f"\nUnsupported / Review Sound Labels:")
    for unk_lbl, count in unsupported_counter.items():
        print(f"  - '{unk_lbl}': {count:3d} (flagged for clinical review)")
    print(f"\nAudio Quality Check:")
    for q_status, count in quality_status_counter.items():
        print(f"  - {q_status:<15}: {count:3d}")
    print("="*55 + "\n")

    return summary


if __name__ == "__main__":
    prepare_dataset()
