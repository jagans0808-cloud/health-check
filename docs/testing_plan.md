# Testing Plan: Smart Lung Mapping System

## 1. Objectives
The verification plan validates the end-to-end reliability of the system across audio validation, signal processing, feature calculation, machine learning inference, database persistence, and PDF generation.

---

## 2. Test Matrix

| ID | Test Category | Test Case | Expected Outcome | Verification Tool |
|---|---|---|---|---|
| **T-01** | API Health | `GET /api/health` | Returns `status: "healthy"` and reports active model status. | Pytest (`test_backend.py`) |
| **T-02** | Patient CRUD | Create & retrieve anonymous patient | Patient registered with timestamps; duplicate ID returns HTTP 409 Conflict. | Pytest (`test_backend.py`) |
| **T-03** | Session Mgmt | Create session linked to patient | Session generated with unique ID `SES-...`. | Pytest (`test_backend.py`) |
| **T-04** | Audio Validation | Valid WAV upload | Accepts valid 16-bit PCM WAV (duration >= 2s, SR >= 4000 Hz). | Pytest (`test_backend.py`) |
| **T-05** | Audio Validation | Sub-duration (< 2s) & Corrupt file | Rejects file with descriptive error (HTTP 400). | Pytest (`test_backend.py`) |
| **T-06** | Signal Processing | 80-2000 Hz Bandpass & Normalization | Output is finite float32 array, peak normalized <= 0.95. | Pytest (`test_backend.py`) |
| **T-07** | Feature Extraction | 36-D Acoustic Vector | Returns exact 36 features in fixed order matching `FEATURE_NAMES`. | Pytest (`test_backend.py`) |
| **T-08** | Lung Mapping | Bilateral Contralateral Pairs | Accurately identifies symmetric and asymmetric sound pairs. | Pytest (`test_backend.py`) |
| **T-09** | ReportLab PDF | Multi-page PDF generation | Compiles PDF >= 1 KB with disclaimer, metadata, and tables. | Pytest (`test_backend.py`) |
| **T-10** | Frontend Build | TypeScript & Vite bundling | Clean compilation with zero TypeScript errors. | `npm run build` |

---

## 3. Running Automated Tests in Visual Studio Code

### Backend Automated Test Suite
From the VS Code terminal (PowerShell):
```powershell
# Navigate to backend directory
cd "C:\lung project\smart-lung-mapping\backend"

# Run pytest with verbose output
.\venv\Scripts\python.exe -m pytest tests/test_backend.py -v
```

### Frontend Typecheck & Build Test
```powershell
# Navigate to frontend directory
cd "C:\lung project\smart-lung-mapping\frontend"

# Execute TypeScript validation and build
npm run build
```

