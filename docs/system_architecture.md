# System Architecture: Smart Lung Mapping System

## 1. Executive Summary & Biomedical Context
The **Smart Lung Mapping System** is a desktop-browser-based biomedical software prototype designed to assist students, researchers, and engineers in analyzing respiratory auscultation recordings.

The system addresses four key challenges in computerized respiratory sound analysis:
1. **Signal Conditioning**: Acoustic filtering (80 Hz – 2000 Hz) to suppress heart sounds ($S_1, S_2$) and motion artifacts while retaining vesicular breath sounds and adventitious markers (wheezes, crackles).
2. **Quality Verification**: Pre-inference audio checks (RMS energy, digital clipping, duration, and SNR estimates) to prevent corrupted or silent recordings from being mistakenly classified as normal.
3. **Anatomical Mapping**: Spatial visualization across 8 standard auscultation locations (4 Anterior, 4 Posterior), comparing contralateral lung regions for acoustic asymmetry.
4. **Clinical Safety & Transparency**: Uncalibrated model scores, clear uncertainty thresholds, abstention logic when models are not trained, and non-diagnostic disclaimers.

---

## 2. Component Architecture

```
                       +---------------------------------------+
                       |           React Frontend              |
                       |       (Vite, TypeScript, CSS)         |
                       +---------------------------------------+
                                          |
                                          | REST API (HTTP / JSON / Blob)
                                          v
                       +---------------------------------------+
                       |           FastAPI Backend             |
                       +---------------------------------------+
                                          |
            +-----------------------------+-----------------------------+
            |                             |                             |
            v                             v                             v
+-----------------------+     +-----------------------+     +-----------------------+
|   Audio Processing    |     |   Feature Extraction  |     |   Machine Learning    |
| (SoundFile / Librosa) |     | (36-D Acoustic Vector)|     |  (Inference Engine)   |
| - Format check (WAV)  |     | - MFCCs (13 mean/std) |     | - Scaler transform    |
| - Bandpass (80-2000Hz)|     | - Spectral Centroid   |     | - Random Forest       |
| - Normalization       |     | - Spectral Bandwidth  |     | - Uncertainty flag    |
| - Waveform & Spec Gen |     | - Spectral Rolloff    |     | - Class probabilities |
+-----------------------+     | - ZCR & RMS Energy    |     +-----------------------+
                              +-----------------------+
            |                             |                             |
            +-----------------------------+-----------------------------+
                                          |
                                          v
                       +---------------------------------------+
                       |           Storage Layer               |
                       | - SQLite Database (metadata)          |
                       | - File Storage (WAVs, PNGs, PDFs)     |
                       | - ReportLab (PDF Generation)          |
                       +---------------------------------------+
```

---

## 3. Communication Flow

1. **Patient Registration**: The user registers an anonymous identifier (`PAT-YYYY-XXX`). The ID is indexed in SQLite.
2. **Session Creation**: An auscultation session (`SES-YYYYMMDD-XXXX`) groups recordings taken during a single examination.
3. **Audio Upload & Validation**:
   - The user selects a chest location (e.g., `left_upper_anterior`) and uploads a `.wav` file.
   - The server validates the WAV header, channels, sampling rate, and minimum/maximum duration.
   - Quality assessment calculates RMS amplitude, clipping ratio, and estimated SNR.
   - The file is saved with a randomized UUID filename in `data/uploads/`.
4. **Signal Preprocessing & Feature Extraction**:
   - Resampling to 16,000 Hz if required.
   - Zero-phase 4th-order Butterworth bandpass filtering (80 Hz to 2000 Hz).
   - Peak amplitude scaling to $\pm 0.90$.
   - Extraction of 36 deterministic acoustic features.
5. **Inference & Mapping**:
   - The feature vector is transformed using the pre-fitted `StandardScaler`.
   - The trained classifier computes probabilities for `normal`, `crackles`, `wheezes`, and `combined_crackles_wheezes`.
   - If confidence is below 45% or audio quality is compromised, an uncertainty flag is raised.
   - The result is stored and projected onto the 8-zone anatomical lung map.
6. **Bilateral Comparison**:
   - The server pairs contralateral zones (e.g., Left Upper Anterior $\leftrightarrow$ Right Upper Anterior).
   - Symmetry is evaluated and reported without generating automated diagnoses.
7. **Report Compilation**:
   - ReportLab aggregates metadata, classification tables, bilateral comparisons, and spectrogram images into a multi-page PDF screening document.

