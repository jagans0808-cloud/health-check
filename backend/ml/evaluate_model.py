"""
Smart Lung Mapping System - Model Evaluation Script
---------------------------------------------------
Evaluates the trained Random Forest classifier on independent test samples
and generates confusion matrix visualizations and medical performance reports.
"""

import os
import sys
import json
from pathlib import Path
import joblib
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import classification_report, confusion_matrix, ConfusionMatrixDisplay, accuracy_score, f1_score

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings

def evaluate():
    model_path = settings.MODELS_DIR / settings.ACTIVE_MODEL_FILENAME
    scaler_path = settings.MODELS_DIR / settings.ACTIVE_SCALER_FILENAME
    config_path = settings.MODELS_DIR / settings.ACTIVE_CONFIG_FILENAME
    features_path = settings.PROCESSED_DIR / "features_dataset.joblib"

    if not features_path.exists():
        features_path = settings.PROCESSED_DIR / "icbhi_features.joblib"

    if not (model_path.exists() and scaler_path.exists()):
        print(f"[Error] Trained model files not found in {settings.MODELS_DIR}. Run train_model.py first.")
        sys.exit(1)

    print(f"\nLoading trained model from {model_path}...")
    model = joblib.load(model_path)
    scaler = joblib.load(scaler_path)

    config = {}
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)

    data = joblib.load(features_path)
    X = data["X"]
    y = data["y"]
    classes = data.get("classes", ["combined_crackles_wheezes", "crackles", "normal", "wheezes"])

    # Transform all features with scaler
    X_scaled = scaler.transform(X)
    y_pred = model.predict(X_scaled)
    y_proba = model.predict_proba(X_scaled)

    acc = accuracy_score(y, y_pred)
    macro_f1 = f1_score(y, y_pred, average="macro", zero_division=0)
    weighted_f1 = f1_score(y, y_pred, average="weighted", zero_division=0)
    cm = confusion_matrix(y, y_pred, labels=classes)

    print("\n" + "="*60)
    print(f"EVALUATION REPORT: {config.get('version', 'RF-Classifier')}")
    print("="*60)
    print(f"Total Evaluated Samples: {len(X)}")
    print(f"Overall Accuracy:        {acc*100:.2f}%")
    print(f"Macro F1-Score:          {macro_f1:.4f}")
    print(f"Weighted F1-Score:       {weighted_f1:.4f}")
    print("\nClassification Report:")
    print(classification_report(y, y_pred, labels=classes, zero_division=0))

    print("Confusion Matrix:")
    print(f"Classes: {classes}")
    print(cm)
    print("="*60)

    # Clean display labels for plot
    display_labels = [c.replace("_", " ").title() for c in classes]

    # Generate Confusion Matrix Figure
    fig, ax = plt.subplots(figsize=(8, 7), dpi=200)
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=display_labels)
    disp.plot(cmap="Blues", ax=ax, colorbar=True, values_format="d")
    
    plt.title(f"Respiratory Sound Confusion Matrix\nModel: {config.get('version', 'RF-RESP')} | Samples: {len(X)}", fontsize=12, fontweight="bold", pad=12)
    plt.xlabel("Predicted Sound Pattern", fontsize=10, fontweight="bold")
    plt.ylabel("Ground Truth Pattern", fontsize=10, fontweight="bold")
    plt.xticks(rotation=20, ha="right", fontsize=9)
    plt.yticks(fontsize=9)
    plt.tight_layout()

    # Save to both processed and models directory
    cm_processed_path = settings.PROCESSED_DIR / "confusion_matrix.png"
    cm_models_path = settings.MODELS_DIR / "confusion_matrix.png"
    plt.savefig(str(cm_processed_path))
    plt.savefig(str(cm_models_path))
    plt.close()

    print(f"\n[Saved] Confusion matrix chart saved to:")
    print(f"  - {cm_processed_path}")
    print(f"  - {cm_models_path}")

    # Generate evaluation summary JSON
    eval_summary = {
        "model_version": config.get("version", "RF-RESP"),
        "total_samples": len(X),
        "overall_accuracy": round(float(acc), 4),
        "macro_f1": round(float(macro_f1), 4),
        "weighted_f1": round(float(weighted_f1), 4),
        "classes": classes,
        "confusion_matrix": cm.tolist(),
        "disclaimer": "Educational biomedical research tool. Not certified for diagnostic use."
    }

    eval_json_path = settings.PROCESSED_DIR / "evaluation_summary.json"
    with open(eval_json_path, "w", encoding="utf-8") as f:
        json.dump(eval_summary, f, indent=2)
    print(f"[Saved] Evaluation metrics saved to: {eval_json_path}\n")

if __name__ == "__main__":
    evaluate()
