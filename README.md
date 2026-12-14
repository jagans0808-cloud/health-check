# Smart Lung Mapping System

> **A Biomedical Engineering Prototype for Respiratory Sound Analysis, Anatomical Lung Mapping, and Screening Documentation**

---

## 1. Project Overview

The **Smart Lung Mapping System** is an integrated full-stack biomedical engineering application that enables researchers, clinicians, and students to:
1. Accept and validate respiratory auscultation recordings (`.wav`) via live microphone/digital stethoscope capture or file upload.
2. Condition audio signals via a 4th-order zero-phase Butterworth bandpass filter (80 Hz to 2000 Hz) to eliminate low-frequency heart sounds ($S_1, S_2$) and high-frequency friction artifacts.
3. Assess audio signal quality (RMS energy, digital clipping, duration, and SNR proxy).
4. Extract exactly 36 deterministic acoustic features (13 MFCC means/stds, Spectral Centroid, Bandwidth, Rolloff, Zero-Crossing Rate, and RMS energy).
5. Classify respiratory sounds into **Normal**, **Crackles**, **Wheezes**, and **Combined Crackles & Wheezes** using a trained Random Forest model with a 45% uncertainty threshold.
6. Project results onto an interactive 8-zone anatomical lung map (Anterior and Posterior thoracic views).
7. Perform contralateral bilateral symmetry comparisons across left and right lung zones.
8. Persist sessions and anonymous patient histories in an indexed SQLite database.
9. Generate formal downloadable screening PDF reports using ReportLab.

---

## 2. Dataset Integration & Ground Truth Mapping

The system includes a 336-recording respiratory audio dataset stored in:
```
backend/data/training_audio/
```

### Audio Signal Specifications
- **Total Files**: 336 WAV recordings
- **Format**: 16-bit PCM Mono
- **Native Sampling Rate**: 4,000 Hz (Resampled to 16,000 Hz during signal conditioning)
- **Duration**: 5.0s to 30.0s (Mean: 17.4s)
- **Unique Subjects**: 336 independent patients (`BP1` to `BP336`)

### Clinical Label Mapping Matrix

| Filename Tag | Clinical Interpretation | Sample Count | Target 4-Class Model Class | Training Action |
| :--- | :--- | :---: | :--- | :--- |
| **`N`** | Normal vesicular breath sounds | 105 | **`normal`** | Trainable |
| **`E W`** | Expiratory Wheezes | 117 | **`wheezes`** | Trainable |
| **`I E W`** | Inspiratory & Expiratory Wheezes | 6 | **`wheezes`** | Trainable |
| **`Crep`** | Crepitations (Fine/Coarse Crackles) | 69 | **`crackles`** | Trainable |
| **`C`** | Crackles | 21 | **`crackles`** | Trainable |
| **`I C`** | Inspiratory Crackles | 3 | **`crackles`** | Trainable |
| **`I C E W`** | Inspiratory Crackles & Expiratory Wheezes | 6 | **`combined_crackles_wheezes`** | Trainable |
| **`I C B`** | Inspiratory Crackles with Bronchial sound | 6 | *Excluded from training* | **`review`** (Flagged for Review) |
| **`Bronchial`** | Tubular Bronchial breath sound | 3 | *Excluded from training* | **`review`** (Flagged for Review) |

*Total Trainable Samples*: **327** | *Review/Ambiguous Samples*: **9**

---

## 3. Machine Learning & Feature Pipeline (36 Features)

Features are extracted in a strict deterministic order:
1. **MFCCs (13 Means + 13 Standard Deviations = 26 features)**: Captures cochlear spectral envelope.
2. **Spectral Centroid (Mean + Std = 2 features)**: Center of spectral mass ("brightness").
3. **Spectral Bandwidth (Mean + Std = 2 features)**: Spectral spread.
4. **Spectral Rolloff at 85% (Mean + Std = 2 features)**: Upper boundary of 85% energy.
5. **Zero-Crossing Rate (Mean + Std = 2 features)**: High frequency noisiness/crackles.
6. **RMS Energy (Mean + Std = 2 features)**: Breath power dynamics.

**Total Feature Vector Dimension**: `36` features.

---

## 4. How to Run the ML Pipeline

Open PowerShell in `backend/`:

```powershell
cd "C:\lung project\smart-lung-mapping\backend"
.\venv\Scripts\Activate.ps1
```

### Step 1: Preprocess Audio & Extract Features
Scans the 336 audio recordings, applies the 80–2000 Hz Butterworth filter, and generates `metadata.csv` and `features_36.csv`:
```powershell
python ml/prepare_dataset.py
```

### Step 2: Train the Random Forest Classifier
Performs subject-level train/test split, trains with balanced class weights, and saves model artifacts:
```powershell
python ml/train_model.py
```

### Step 3: Evaluate Model & Generate Confusion Matrix
Computes independent test metrics and saves `confusion_matrix.png`:
```powershell
python ml/evaluate_model.py
```

### Step 4: Run CLI Single-File Audio Prediction
Test any `.wav` file directly from the terminal with the 45% uncertainty gate:
```powershell
python ml/predict_audio.py "data/training_audio/BP105_Lung Fibrosis,Crep,A U R,44,M.wav"
```

---

## 5. Web Application Startup

### One-Click Startup (Recommended)
Double-click [`start_servers.bat`](file:///C:/lung%20project/smart-lung-mapping/start_servers.bat) in File Explorer or VS Code.

### Manual Terminal Startup

**Terminal 1 (Backend - FastAPI)**:
```powershell
cd "C:\lung project\smart-lung-mapping\backend"
.\venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 (Frontend - React + Vite)**:
```powershell
cd "C:\lung project\smart-lung-mapping\frontend"
npm run dev
```

Open your browser to: **`http://localhost:5173`**

---

## 6. Running Automated Tests

Run the complete 14-test suite:
```powershell
cd "C:\lung project\smart-lung-mapping\backend"
.\venv\Scripts\Activate.ps1
python -m pytest tests/ -v
```

---

## 7. Medical Disclaimer

> **Research and Educational Prototype Only**:
> This system is designed as an engineering demonstration and academic research tool. It is **not** certified, approved, or intended for autonomous clinical diagnosis or patient triage. All outputs represent heuristic pattern indicators that require expert clinical correlation.
