"""
Smart Lung Mapping System - Lung Mapping Logic
-----------------------------------------------
Associates audio recordings and their ML inference outputs with discrete
anatomical lung auscultation sites.

Strict Biomedical Principles:
1. Missing locations are strictly labeled missing (color: 'grey').
2. Poor-quality or silent recordings are flagged (color: 'grey' or 'orange' with explicit warning), never assumed normal.
3. Color Codes:
   - 'green': Model-predicted normal respiratory sound pattern with acceptable quality.
   - 'orange': Detected adventitious sounds (crackles or wheezes).
   - 'red': High-priority review flag (combined crackles & wheezes).
   - 'grey': Missing recording, poor audio quality, or uncertain/abstaining model result.
4. Bilateral comparison evaluates symmetry between paired anatomical sites
   (e.g., Left Upper Anterior vs. Right Upper Anterior) without attempting automated diagnosis.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from .config import settings
from .models import AudioRecording, AnalysisResult


def resolve_zone_color(recording: Optional[AudioRecording], analysis: Optional[AnalysisResult]) -> str:
    """
    Determines UI color mapping according to clinical auscultation protocol:
    - grey: No recording, poor quality, or uncertain result
    - green: Valid recording with predicted normal sound pattern
    - orange: Valid recording with predicted crackles or wheezes
    - red: Valid recording with combined crackles & wheezes (urgent review)
    """
    if recording is None:
        return "grey"

    # Poor, silent, or clipped audio cannot be considered normal
    if recording.quality_status in ["poor", "silent", "clipped", "uncertain"]:
        return "grey"

    if analysis is None:
        # Recording exists but unanalyzed
        return "grey"

    if analysis.is_uncertain:
        return "grey"

    pred = analysis.predicted_category.lower()
    if pred == "normal":
        return "green"
    elif pred in ["crackles", "wheezes"]:
        return "orange"
    elif pred == "combined_crackles_wheezes":
        return "red"
    else:
        return "grey"


def build_session_lung_map(
    session_id: str,
    patient_id: str,
    recordings_map: Dict[str, AudioRecording]
) -> Dict[str, Any]:
    """
    Assembles complete anatomical map across all standard locations for a given session.
    """
    zones = []
    recorded_count = 0
    analyzed_count = 0

    for loc in settings.STANDARD_LOCATIONS:
        loc_id = loc["id"]
        rec = recordings_map.get(loc_id)
        
        has_rec = rec is not None
        if has_rec:
            recorded_count += 1

        analysis = rec.analysis if has_rec else None
        if analysis is not None:
            analyzed_count += 1

        color = resolve_zone_color(rec, analysis)

        zone_data = {
            "location_id": loc_id,
            "name": loc["name"],
            "side": loc["side"],
            "view": loc["view"],
            "zone": loc["zone"],
            "has_recording": has_rec,
            "recording_id": rec.recording_id if has_rec else None,
            "quality_status": rec.quality_status if has_rec else None,
            "predicted_category": analysis.predicted_category if analysis else None,
            "confidence_score": analysis.confidence_score if analysis else None,
            "review_priority": analysis.review_priority if analysis else None,
            "color_code": color,
            "created_at": rec.created_at if has_rec else None,
            "audio_stream_url": f"/api/recordings/{rec.recording_id}/stream" if has_rec else None,
        }
        zones.append(zone_data)

    return {
        "session_id": session_id,
        "patient_id": patient_id,
        "total_locations": len(settings.STANDARD_LOCATIONS),
        "recorded_locations": recorded_count,
        "analyzed_locations": analyzed_count,
        "zones": zones,
        "legend": {
            "green": "Model-predicted normal respiratory sound pattern",
            "orange": "Possible abnormal sound pattern (crackles / wheezes)",
            "red": "High-priority review flag (combined adventitious sounds)",
            "grey": "Missing recording, poor quality, or unclassified/uncertain"
        },
        "disclaimer": "Research prototype for auscultation analysis. Not clinically validated for diagnostic use."
    }


def compare_bilateral_zones(lung_map_zones: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Compares corresponding anatomical left and right auscultation locations.
    Pairs:
    - Left Upper Anterior <-> Right Upper Anterior
    - Left Lower Anterior <-> Right Lower Anterior
    - Left Upper Posterior <-> Right Upper Posterior
    - Left Lower Posterior <-> Right Lower Posterior
    """
    zones_by_id = {z["location_id"]: z for z in lung_map_zones}

    pairs_def = [
        {"name": "Upper Anterior", "view": "Anterior", "left": "left_upper_anterior", "right": "right_upper_anterior"},
        {"name": "Lower Anterior", "view": "Anterior", "left": "left_lower_anterior", "right": "right_lower_anterior"},
        {"name": "Upper Posterior", "view": "Posterior", "left": "left_upper_posterior", "right": "right_upper_posterior"},
        {"name": "Lower Posterior", "view": "Posterior", "left": "left_lower_posterior", "right": "right_lower_posterior"},
    ]

    comparisons = []
    for pair in pairs_def:
        lz = zones_by_id.get(pair["left"])
        rz = zones_by_id.get(pair["right"])

        l_cat = lz.get("predicted_category") if lz and lz.get("has_recording") else None
        r_cat = rz.get("predicted_category") if rz and rz.get("has_recording") else None

        if not (lz and lz.get("has_recording")) or not (rz and rz.get("has_recording")):
            is_symmetric = None
            notes = "Incomplete recording pair. Both contralateral locations must be recorded for bilateral comparison."
        elif l_cat is None or r_cat is None:
            is_symmetric = None
            notes = "Pending analysis on one or both recordings."
        elif l_cat == r_cat:
            is_symmetric = True
            notes = f"Acoustic classification symmetry observed (both classified as '{l_cat}')."
        else:
            is_symmetric = False
            notes = f"Acoustic asymmetry detected: Left is '{l_cat}', Right is '{r_cat}'. Requires clinical review."

        comparisons.append({
            "zone_name": pair["name"],
            "view": pair["view"],
            "left_location_id": pair["left"],
            "right_location_id": pair["right"],
            "left_recording": lz,
            "right_recording": rz,
            "is_symmetric": is_symmetric,
            "comparison_notes": notes
        })

    return comparisons

