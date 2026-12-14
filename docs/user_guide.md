# User Guide: Smart Lung Mapping System

## 1. Introduction
The **Smart Lung Mapping System** is a biomedical web application designed for analyzing auscultation recordings, visualizing findings on an 8-zone anatomical lung map, and generating screening documentation.

---

## 2. Anatomical Recording Locations

The prototype defines 8 standard thoracic auscultation recording sites:

### Anterior (Front View)
1. **Right Upper Anterior (RUA)**: 2nd intercostal space, right midclavicular line.
2. **Left Upper Anterior (LUA)**: 2nd intercostal space, left midclavicular line.
3. **Right Lower Anterior (RLA)**: 4th-5th intercostal space, right midclavicular/anterior axillary line.
4. **Left Lower Anterior (LLA)**: 4th-5th intercostal space, left midclavicular line.

### Posterior (Back View)
5. **Left Upper Posterior (LUP)**: Interscapular region (T2-T4), left side.
6. **Right Upper Posterior (RUP)**: Interscapular region (T2-T4), right side.
7. **Left Lower Posterior (LLP)**: Lung base (T9-T10), left infrascapular area.
8. **Right Lower Posterior (RLP)**: Lung base (T9-T10), right infrascapular area.

*Note: In any clinical study, the recording protocol must be standardized and approved by an authorized clinical advisor.*

---

## 3. Step-by-Step Workflow

### Step 1: Register an Anonymous Patient ID
1. Navigate to the **Patients** page.
2. Enter an anonymous code (e.g., `PAT-2024-001`).
3. Click **Register Patient**.

### Step 2: Start a Session & Upload Recordings
1. On the **Patients** page, click **+ New Session** next to the patient.
2. The system directs you to the **Record / Upload** page with the patient and session pre-selected.
3. Select an anatomical site (e.g., `Left Upper Anterior`).
4. Choose a `.wav` recording file.
5. Click **Upload & Validate Audio**.
6. The system checks the file integrity, RMS energy, clipping, and SNR.
7. Click **Run ML Analysis Now** to extract acoustic features and run model inference.

### Step 3: Inspect the Interactive Lung Map
1. Click the **Lung Map** tab.
2. Review the anterior and posterior anatomical chest views.
3. Auscultation sites are colored based on classification:
   - **Green**: Model-predicted normal vesicular pattern.
   - **Orange**: Detected adventitious pattern (crackles or wheezes).
   - **Red**: High-priority review flag (combined crackles & wheezes).
   - **Grey**: Missing recording, poor audio quality, or uncertain result.
4. Click any zone marker to view recording parameters, play back the audio, and open spectral analysis.

### Step 4: Evaluate Bilateral Symmetry
1. Click the **Bilateral Comparison** tab.
2. The page presents contralateral left/right pairs side by side.
3. Review whether bilateral zones show acoustic symmetry or asymmetry.

### Step 5: Export Screening PDF Report
1. Click the **Reports** tab.
2. Review the session coverage summary.
3. Click **Download Compiled PDF Report** to save a multi-page PDF document.

