"""
Smart Lung Mapping System - Random Forest Model Training Pipeline
-----------------------------------------------------------------
Trains a multi-class Random Forest Classifier on 36-D acoustic features
extracted from the 336 respiratory recordings.

Biomedical ML Rigor:
1. Patient-wise Stratified Split: Subject-level disjoint partitioning 
   (zero data leakage between train and test sets).
2. Standard feature scaling fitted ONLY on the training split.
3. Class-weighted learning to counter class imbalance (e.g. 105 normal vs 6 combined).
4. Independent test set evaluation (Precision, Recall, F1, Macro-F1).
5. Comprehensive artifact serialization:
   - backend/data/models/respiratory_rf_model.joblib
   - backend/data/models/respiratory_scaler.joblib
   - backend/data/models/lung_sound_classifier.joblib (alias for API inference)
   - backend/data/models/feature_scaler.joblib (alias for API inference)
   - backend/data/models/feature_names.json
   - backend/data/models/class_labels.json
   - backend/data/models/model_metadata.json
   - backend/data/models/model_config.json
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime
from collections import Counter
import joblib
import numpy as np
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, f1_score, accuracy_score

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.feature_extraction import FEATURE_NAMES

FEATURES_DATASET_PATH = settings.PROCESSED_DIR / "features_dataset.joblib"
LEGACY_FEATURES_PATH = settings.PROCESSED_DIR / "icbhi_features.joblib"


def train_classifier():
    features_file = FEATURES_DATASET_PATH if FEATURES_DATASET_PATH.exists() else LEGACY_FEATURES_PATH
    if not features_file.exists():
        print(f"[Error] Features file not found at {features_file}. Run prepare_dataset.py first.")
        sys.exit(1)

    print("\n=======================================================")
    print("SMART LUNG MAPPING SYSTEM - MODEL TRAINING PIPELINE")
    print("=======================================================")
    print(f"Loading extracted features from: {features_file}")
    data = joblib.load(features_file)
    
    X = data["X"]
    y = data["y"]
    patient_ids = data["patient_ids"]
    classes = data.get("classes", sorted(list(set(y))))
    feature_names = data.get("feature_names", FEATURE_NAMES)

    assert len(X) == len(y) == len(patient_ids), "Mismatched dataset lengths!"
    assert X.shape[1] == 36, f"Expected 36 features, found {X.shape[1]}!"

    print(f"Total Trainable Samples: {len(X)}")
    print(f"Feature Dimension: {X.shape[1]} features")
    print(f"Unique Patient Subjects: {len(set(patient_ids))}")
    print(f"Target Classes ({len(classes)}): {classes}")

    class_counts = Counter(y)
    print("\nClass Distribution:")
    for cls in classes:
        cnt = class_counts.get(cls, 0)
        pct = cnt / len(y) * 100
        print(f"  - {cls:<26}: {cnt:3d} ({pct:5.1f}%)")

    # Document rare class limitation
    if class_counts.get("combined_crackles_wheezes", 0) < 10:
        print("\n[Biomedical Notice] 'combined_crackles_wheezes' has limited sample support (6 recordings).")
        print("  Balanced class weighting will be applied to prevent minority class neglect.")

    # 1. Subject-level Stratified Train / Test Partitioning
    # Since each recording corresponds to a distinct patient ID, stratified train_test_split
    # provides subject-disjoint partitioning with balanced class proportions in test set.
    test_ratio = 0.20
    random_seed = 42

    X_train, X_test, y_train, y_test, pids_train, pids_test = train_test_split(
        X, y, patient_ids,
        test_size=test_ratio,
        stratify=y,
        random_state=random_seed
    )

    # Verify zero subject overlap
    train_pid_set = set(pids_train)
    test_pid_set = set(pids_test)
    overlap = train_pid_set.intersection(test_pid_set)
    assert len(overlap) == 0, f"Critical Data Leakage! Overlapping subject IDs: {overlap}"
    print(f"\n[Verified] Subject-Disjoint Partitioning:")
    print(f"  Training Split: {len(X_train)} subjects ({len(train_pid_set)} unique IDs)")
    print(f"  Testing Split:  {len(X_test)} subjects ({len(test_pid_set)} unique IDs)")
    print(f"  Subject Overlap: 0 (Strict Zero Data Leakage)")

    # 2. Fit Feature Scaler STRICTLY on Training Split
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    print("\n[StandardScaler] Fitted strictly on training partition.")

    # 3. Model Training: Random Forest Classifier
    print("Training Random Forest Classifier with balanced class weights...")
    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_split=4,
        min_samples_leaf=1,
        class_weight="balanced",
        random_state=random_seed,
        n_jobs=-1
    )
    model.fit(X_train_scaled, y_train)

    # 4. Evaluation on Independent Test Set
    y_pred_test = model.predict(X_test_scaled)
    y_pred_train = model.predict(X_train_scaled)

    train_acc = accuracy_score(y_train, y_pred_train)
    test_acc = accuracy_score(y_test, y_pred_test)
    macro_f1 = f1_score(y_test, y_pred_test, average="macro", zero_division=0)
    weighted_f1 = f1_score(y_test, y_pred_test, average="weighted", zero_division=0)

    cm = confusion_matrix(y_test, y_pred_test, labels=classes)
    report_dict = classification_report(y_test, y_pred_test, labels=classes, output_dict=True, zero_division=0)
    report_str = classification_report(y_test, y_pred_test, labels=classes, zero_division=0)

    # 5. 5-Fold Stratified Cross-Validation
    print("\nRunning 5-Fold Stratified Cross-Validation on complete dataset...")
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=random_seed)
    cv_scores = []
    for train_k, test_k in skf.split(X, y):
        k_scaler = StandardScaler()
        X_tr_k = k_scaler.fit_transform(X[train_k])
        X_te_k = k_scaler.transform(X[test_k])
        k_model = RandomForestClassifier(
            n_estimators=150, max_depth=12, min_samples_split=4,
            class_weight="balanced", random_state=random_seed, n_jobs=-1
        )
        k_model.fit(X_tr_k, y[train_k])
        cv_scores.append(accuracy_score(y[test_k], k_model.predict(X_te_k)))
    
    cv_mean = float(np.mean(cv_scores))
    cv_std = float(np.std(cv_scores))

    print("\n" + "="*55)
    print("INDEPENDENT TEST SET PERFORMANCE")
    print("="*55)
    print(f"Training Accuracy:   {train_acc*100:.2f}%")
    print(f"Test Set Accuracy:   {test_acc*100:.2f}%")
    print(f"Macro F1-Score:      {macro_f1:.4f}")
    print(f"Weighted F1-Score:   {weighted_f1:.4f}")
    print(f"5-Fold CV Accuracy:  {cv_mean*100:.2f}% (+/- {cv_std*100:.2f}%)")
    print("\nClassification Report (Independent Test Split):")
    print(report_str)
    print("Confusion Matrix:")
    print(f"Class Order: {classes}")
    print(cm)
    print("="*55)

    # 6. Model Serialization
    timestamp_str = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    version_tag = f"RF-RESP-{datetime.utcnow().strftime('%Y%m%d')}"
    settings.MODELS_DIR.mkdir(parents=True, exist_ok=True)

    # Save primary model files as required by prompt
    rf_model_path = settings.MODELS_DIR / "respiratory_rf_model.joblib"
    rf_scaler_path = settings.MODELS_DIR / "respiratory_scaler.joblib"
    joblib.dump(model, rf_model_path)
    joblib.dump(scaler, rf_scaler_path)

    # Also save with standard app filenames for immediate runtime inference
    active_model_path = settings.MODELS_DIR / settings.ACTIVE_MODEL_FILENAME
    active_scaler_path = settings.MODELS_DIR / settings.ACTIVE_SCALER_FILENAME
    joblib.dump(model, active_model_path)
    joblib.dump(scaler, active_scaler_path)

    # Save feature names json
    feat_names_path = settings.MODELS_DIR / "feature_names.json"
    with open(feat_names_path, "w", encoding="utf-8") as f:
        json.dump(feature_names, f, indent=2)

    # Save class labels json
    class_labels_path = settings.MODELS_DIR / "class_labels.json"
    with open(class_labels_path, "w", encoding="utf-8") as f:
        json.dump(classes, f, indent=2)

    # Save model metadata & config JSONs
    metadata_payload = {
        "version": version_tag,
        "model_type": "RandomForestClassifier",
        "n_estimators": 200,
        "max_depth": 12,
        "trained_at": datetime.utcnow().isoformat(),
        "training_samples": len(X_train),
        "test_samples": len(X_test),
        "total_samples": len(X),
        "feature_dim": 36,
        "classes": classes,
        "feature_names": feature_names,
        "metrics": {
            "train_accuracy": round(float(train_acc), 4),
            "test_accuracy": round(float(test_acc), 4),
            "macro_f1": round(float(macro_f1), 4),
            "weighted_f1": round(float(weighted_f1), 4),
            "cv_accuracy_mean": round(float(cv_mean), 4),
            "cv_accuracy_std": round(float(cv_std), 4),
            "per_class": {
                cls: {
                    "precision": round(float(report_dict[cls]["precision"]), 4),
                    "recall": round(float(report_dict[cls]["recall"]), 4),
                    "f1": round(float(report_dict[cls]["f1-score"]), 4),
                    "support": int(report_dict[cls]["support"])
                }
                for cls in classes if cls in report_dict
            }
        },
        "disclaimer": "Student biomedical engineering prototype. For research & screening education only. Not clinically validated for diagnostic decision-making."
    }

    model_metadata_path = settings.MODELS_DIR / "model_metadata.json"
    model_config_path = settings.MODELS_DIR / settings.ACTIVE_CONFIG_FILENAME
    with open(model_metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata_payload, f, indent=2)
    with open(model_config_path, "w", encoding="utf-8") as f:
        json.dump(metadata_payload, f, indent=2)

    # Save evaluation summary in processed directory as well
    eval_json_path = settings.PROCESSED_DIR / "evaluation_results.json"
    with open(eval_json_path, "w", encoding="utf-8") as f:
        json.dump(metadata_payload, f, indent=2)

    print("\n[Serialized Artifacts Saved]:")
    print(f"  - Model:         {rf_model_path}")
    print(f"  - Scaler:        {rf_scaler_path}")
    print(f"  - Active Model:  {active_model_path}")
    print(f"  - Features List: {feat_names_path}")
    print(f"  - Class Labels:  {class_labels_path}")
    print(f"  - Metadata:      {model_metadata_path}")
    print(f"  - Model Config:  {model_config_path}")
    print("\nTraining Phase Complete!")

    return metadata_payload


if __name__ == "__main__":
    train_classifier()
