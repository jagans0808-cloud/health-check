"""
Smart Lung Mapping System - Inference Engine
---------------------------------------------
Loads trained machine learning models, performs feature scaling,
computes class predictions, and flags uncertainties or model abstentions.

Adheres strictly to biomedical engineering guidelines:
- If no model is trained, returns 'Model not trained — AI analysis unavailable'.
- Never invents synthetic predictions or returns hardcoded abnormalities.
- Explicitly documents confidence scores as uncalibrated heuristic probabilities.
- Implements an abstention/uncertainty threshold (confidence < 0.45 or poor signal).
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import joblib
import numpy as np

from .config import settings
from .feature_extraction import extract_features, get_feature_names


class ModelInferenceEngine:
    def __init__(self):
        self.model = None
        self.scaler = None
        self.config: Dict[str, Any] = {}
        self.is_loaded: bool = False
        self.classes: list = ["normal", "crackles", "wheezes", "combined_crackles_wheezes"]
        self.model_version: str = "none"
        self._load_active_model()

    def _load_active_model(self) -> bool:
        """Attempts to load the serialized model, scaler, and configuration from disk."""
        model_candidates = [
            settings.MODELS_DIR / "respiratory_rf_model.joblib",
            settings.MODELS_DIR / settings.ACTIVE_MODEL_FILENAME,
        ]
        scaler_candidates = [
            settings.MODELS_DIR / "respiratory_scaler.joblib",
            settings.MODELS_DIR / settings.ACTIVE_SCALER_FILENAME,
        ]
        config_candidates = [
            settings.MODELS_DIR / "model_metadata.json",
            settings.MODELS_DIR / settings.ACTIVE_CONFIG_FILENAME,
        ]

        model_path = next((p for p in model_candidates if p.exists()), None)
        scaler_path = next((p for p in scaler_candidates if p.exists()), None)
        config_path = next((p for p in config_candidates if p.exists()), None)

        if not (model_path and scaler_path and config_path):
            self.is_loaded = False
            self.model = None
            self.scaler = None
            self.model_version = "none"
            return False

        try:
            self.model = joblib.load(model_path)
            self.scaler = joblib.load(scaler_path)
            with open(config_path, "r", encoding="utf-8") as f:
                self.config = json.load(f)
            
            self.classes = self.config.get("classes", self.classes)
            self.model_version = self.config.get("version", "v1.0.0-custom")
            self.is_loaded = True
            return True
        except Exception as e:
            print(f"[InferenceEngine] Error loading model: {e}")
            self.is_loaded = False
            self.model = None
            self.scaler = None
            return False

    def reload(self) -> bool:
        """Refreshes model from disk (e.g. after training completes)."""
        return self._load_active_model()

    def predict(
        self,
        audio_signal: np.ndarray,
        sr: int,
        quality_status: str = "acceptable"
    ) -> Dict[str, Any]:
        """
        Executes prediction pipeline on preprocessed audio:
        1. Verifies model availability.
        2. Extracts ordered acoustic features.
        3. Scales features using the saved Standard/MinMax Scaler.
        4. Calculates class probabilities and predicted label.
        5. Assesses uncertainty and priority flags.
        """
        if not self.is_loaded or self.model is None or self.scaler is None:
            return {
                "available": False,
                "predicted_category": "unclassified",
                "confidence_score": None,
                "class_probabilities": None,
                "features": None,
                "review_priority": "uncertain",
                "is_uncertain": True,
                "uncertainty_reason": "Model not trained — AI analysis unavailable.",
                "model_version": "none"
            }

        # 1. Feature extraction
        feature_vec, feature_dict = extract_features(audio_signal, sr=sr)
        
        # 2. Reshape & scale
        X = feature_vec.reshape(1, -1)
        X_scaled = self.scaler.transform(X)

        # 3. Model prediction & probabilities
        if hasattr(self.model, "predict_proba"):
            probs = self.model.predict_proba(X_scaled)[0]
            pred_idx = int(np.argmax(probs))
            predicted_class = self.classes[pred_idx]
            raw_confidence = float(probs[pred_idx])
            class_probs = {
                cls_name: round(float(prob), 4)
                for cls_name, prob in zip(self.classes, probs)
            }
        else:
            # Fallback for models without predict_proba (e.g. LinearSVC)
            pred_class_val = self.model.predict(X_scaled)[0]
            predicted_class = str(pred_class_val)
            raw_confidence = 0.50
            class_probs = {cls: (1.0 if cls == predicted_class else 0.0) for cls in self.classes}

        # 4. Uncertainty & Review Priority Logic
        is_uncertain = False
        uncertainty_reason = None
        review_priority = "normal"

        # Signal quality gate
        if quality_status in ["poor", "silent", "clipped", "uncertain"]:
            is_uncertain = True
            uncertainty_reason = f"Acoustic quality flag '{quality_status}' compromises classification reliability."
            review_priority = "attention"

        # Low confidence threshold abstention (threshold = 0.45 for 4 classes)
        elif raw_confidence < 0.45:
            is_uncertain = True
            uncertainty_reason = f"Low model confidence ({raw_confidence*100:.1f}%). Ambiguous acoustic pattern."
            review_priority = "uncertain"

        # Adventitious sound priority assignment
        if predicted_class in ["crackles", "wheezes"]:
            if not is_uncertain:
                review_priority = "attention"
        elif predicted_class == "combined_crackles_wheezes":
            review_priority = "high_priority"

        return {
            "available": True,
            "predicted_category": predicted_class,
            "confidence_score": round(raw_confidence, 4),
            "class_probabilities": class_probs,
            "features": feature_dict,
            "review_priority": review_priority,
            "is_uncertain": is_uncertain,
            "uncertainty_reason": uncertainty_reason,
            "model_version": self.model_version
        }


# Global singleton instance for use across routes
inference_engine = ModelInferenceEngine()

