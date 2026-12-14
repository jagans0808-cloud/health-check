import React, { useState, useEffect, useRef } from 'react';
import {
  Upload,
  Mic,
  MicOff,
  AlertCircle,
  CheckCircle,
  FileAudio,
  ArrowRight,
  UserPlus,
  Users,
  RotateCcw,
  Sparkles,
  MapPin,
  Stethoscope,
  Activity,
  Layers,
  ChevronRight
} from 'lucide-react';
import { Patient, Session, StandardLocation, AudioRecording } from '../types';
import { apiService } from '../services/api';
import { encodeWav } from '../services/wavEncoder';

interface RecordingPageProps {
  initialPatientId?: string;
  initialSessionId?: string;
  initialLocation?: string;
  onNavigate: (tab: string, context?: any) => void;
}

export const RecordingPage: React.FC<RecordingPageProps> = ({
  initialPatientId,
  initialSessionId,
  initialLocation,
  onNavigate
}) => {
  // Workflow Step: 1 = Patient Registration / Selection, 2 = Feed Audio Signal, 3 = Result / Next Location
  const [currentStep, setCurrentStep] = useState<1 | 2>(initialPatientId ? 2 : 1);

  // Existing cohorts
  const [patients, setPatients] = useState<Patient[]>([]);
  const [sessions, setSessions] = useState<Session[]>([]);
  const [locations, setLocations] = useState<StandardLocation[]>([]);
  const [recordedLocationsInSession, setRecordedLocationsInSession] = useState<string[]>([]);

  // Step 1: Patient Registration Mode ('new' | 'existing')
  const [regMode, setRegMode] = useState<'new' | 'existing'>('new');
  
  // New Patient Form Fields
  const [newPatientId, setNewPatientId] = useState('');
  const [sessionNotes, setSessionNotes] = useState('Routine thoracic auscultation');
  const [ageGroup, setAgeGroup] = useState('Adult (18-64)');
  const [subjectPosture, setSubjectPosture] = useState('Sitting Upright');
  const [clinicalNotes, setClinicalNotes] = useState('');

  // Selected Existing Patient & Session
  const [selectedPatientId, setSelectedPatientId] = useState(initialPatientId || '');
  const [selectedSessionId, setSelectedSessionId] = useState(initialSessionId || '');

  // Step 2: Feed Audio Signal Fields
  const [selectedLocation, setSelectedLocation] = useState(initialLocation || 'left_upper_anterior');
  const [audioSource, setAudioSource] = useState<'upload' | 'live'>('upload');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [verifiedSr, setVerifiedSr] = useState<number | ''>('');

  // Live Recording state
  const [isRecording, setIsRecording] = useState(false);
  const [recordingSeconds, setRecordingSeconds] = useState(0);
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);
  const [recordedAudioUrl, setRecordedAudioUrl] = useState<string | null>(null);

  const audioContextRef = useRef<AudioContext | null>(null);
  const mediaStreamRef = useRef<MediaStream | null>(null);
  const processorNodeRef = useRef<ScriptProcessorNode | null>(null);
  const recordedSamplesRef = useRef<Float32Array[]>([]);
  const timerIntervalRef = useRef<any>(null);

  // Submission & Processing States
  const [submittingPatient, setSubmittingPatient] = useState(false);
  const [uploadingAudio, setUploadingAudio] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [uploadedRecording, setUploadedRecording] = useState<AudioRecording | null>(null);

  // Load patients and standard auscultation locations
  const loadData = async () => {
    try {
      const [pList, locList] = await Promise.all([
        apiService.listPatients(),
        apiService.getLocations()
      ]);
      setPatients(pList);
      setLocations(locList);

      if (pList.length === 0) {
        setRegMode('new');
      } else if (!selectedPatientId && !initialPatientId) {
        // If patients exist, default to first or keep 'new'
      }
    } catch (err: any) {
      console.error(err);
    }
  };

  useEffect(() => {
    loadData();
    if (initialLocation) {
      setSelectedLocation(initialLocation);
    }
  }, [initialLocation]);

  // Load sessions and check which locations are already recorded for this session
  useEffect(() => {
    if (selectedPatientId) {
      apiService.listPatientSessions(selectedPatientId).then(async (sessList) => {
        setSessions(sessList);
        const activeSess = selectedSessionId || (sessList.length > 0 ? sessList[0].session_id : '');
        if (activeSess) {
          setSelectedSessionId(activeSess);
          // Check recorded locations
          try {
            const mapRes = await apiService.getLungMap(activeSess);
            const recorded = mapRes.zones.filter((z) => z.has_recording).map((z) => z.location_id);
            setRecordedLocationsInSession(recorded);
          } catch {}
        }
      }).catch(console.error);
    }
  }, [selectedPatientId, selectedSessionId]);

  // Generate suggested Anonymous Patient ID
  const generateRandomId = () => {
    const year = new Date().getFullYear();
    const rand = Math.floor(100 + Math.random() * 900);
    setNewPatientId(`PAT-${year}-${rand}`);
  };

  // --- STEP 1: PROCEED TO AUDIO FEEDING ---
  const handleProceedFromRegistration = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmittingPatient(true);

    try {
      if (regMode === 'new') {
        const cleanId = newPatientId.trim();
        if (!cleanId) {
          setError('Please provide an Anonymous Patient ID.');
          setSubmittingPatient(false);
          return;
        }

        const patientNotes = `Cohort: ${ageGroup} | Posture: ${subjectPosture}${clinicalNotes ? ' | ' + clinicalNotes.trim() : ''}`;
        const patient = await apiService.createPatient(cleanId, patientNotes);
        const session = await apiService.createSession(cleanId, sessionNotes.trim() || 'Auscultation Session');

        setPatients((prev) => [patient, ...prev]);
        setSelectedPatientId(patient.patient_id);
        setSelectedSessionId(session.session_id);
        setSessions([session]);
      } else {
        if (!selectedPatientId) {
          setError('Please select a registered patient from the dropdown.');
          setSubmittingPatient(false);
          return;
        }
        if (!selectedSessionId) {
          // Auto create a session for existing patient if none selected
          const session = await apiService.createSession(selectedPatientId, 'Auscultation session');
          setSessions((prev) => [session, ...prev]);
          setSelectedSessionId(session.session_id);
        }
      }

      // Advance to Step 2: Feed Audio Signal
      setCurrentStep(2);
      setUploadedRecording(null);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } catch (err: any) {
      setError(err.message || 'Registration failed.');
    } finally {
      setSubmittingPatient(false);
    }
  };

  // --- LIVE MICROPHONE / STETHOSCOPE RECORDING ---
  const startLiveRecording = async () => {
    setError(null);
    setRecordedBlob(null);
    setRecordedAudioUrl(null);
    recordedSamplesRef.current = [];
    setRecordingSeconds(0);

    try {
      // Disabling browser noise cancelling to retain biological breath acoustics
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: false,
          noiseSuppression: false,
          autoGainControl: false,
          channelCount: 1,
        }
      });
      mediaStreamRef.current = stream;

      const audioCtx = new (window.AudioContext || (window as any).webkitAudioContext)({ sampleRate: 16000 });
      audioContextRef.current = audioCtx;

      const source = audioCtx.createMediaStreamSource(stream);
      const processor = audioCtx.createScriptProcessor(4096, 1, 1);
      processorNodeRef.current = processor;

      processor.onaudioprocess = (e) => {
        const inputData = e.inputBuffer.getChannelData(0);
        recordedSamplesRef.current.push(new Float32Array(inputData));
      };

      source.connect(processor);
      processor.connect(audioCtx.destination);

      setIsRecording(true);
      timerIntervalRef.current = setInterval(() => {
        setRecordingSeconds((prev) => prev + 1);
      }, 1000);
    } catch (err: any) {
      setError(`Microphone access error: ${err.message || err.name}. Please ensure your recording device is connected.`);
      setIsRecording(false);
    }
  };

  const stopLiveRecording = () => {
    setIsRecording(false);
    if (timerIntervalRef.current) clearInterval(timerIntervalRef.current);

    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      mediaStreamRef.current = null;
    }

    if (processorNodeRef.current) {
      processorNodeRef.current.disconnect();
      processorNodeRef.current = null;
    }

    if (audioContextRef.current) {
      audioContextRef.current.close().catch(() => {});
      audioContextRef.current = null;
    }

    const chunks = recordedSamplesRef.current;
    if (chunks.length === 0) {
      setError('No audio captured. Please try recording again.');
      return;
    }

    const totalLength = chunks.reduce((acc, c) => acc + c.length, 0);
    const merged = new Float32Array(totalLength);
    let offset = 0;
    for (const chunk of chunks) {
      merged.set(chunk, offset);
      offset += chunk.length;
    }

    const wavBlob = encodeWav(merged, 16000);
    setRecordedBlob(wavBlob);
    setRecordedAudioUrl(URL.createObjectURL(wavBlob));
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      if (!file.name.toLowerCase().endsWith('.wav')) {
        setError('Only standard WAV audio format (.wav) is supported.');
        setSelectedFile(null);
        return;
      }
      setSelectedFile(file);
      setError(null);
      setUploadedRecording(null);
    }
  };

  // --- SUBMIT AUDIO SIGNAL ---
  const handleFeedAudioSignal = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedPatientId || !selectedSessionId || !selectedLocation) {
      setError('Missing patient or recording location parameters.');
      return;
    }

    let fileToUpload: File | null = null;
    if (audioSource === 'upload') {
      if (!selectedFile) {
        setError('Please select a WAV file to feed.');
        return;
      }
      fileToUpload = selectedFile;
    } else {
      if (!recordedBlob) {
        setError('Please record audio before submitting.');
        return;
      }
      fileToUpload = new File([recordedBlob], `${selectedLocation}_auscultation.wav`, { type: 'audio/wav' });
    }

    setUploadingAudio(true);
    setError(null);

    const formData = new FormData();
    formData.append('file', fileToUpload);
    formData.append('patient_id', selectedPatientId);
    formData.append('session_id', selectedSessionId);
    formData.append('recording_location', selectedLocation);
    if (verifiedSr) {
      formData.append('verified_sr', verifiedSr.toString());
    }

    try {
      const rec = await apiService.uploadRecording(formData);
      setUploadedRecording(rec);
      setRecordedLocationsInSession((prev) => [...prev, selectedLocation]);
      setSelectedFile(null);
      setRecordedBlob(null);
      setRecordedAudioUrl(null);
      setRecordingSeconds(0);
    } catch (err: any) {
      setError(err.message || 'Signal validation failed.');
    } finally {
      setUploadingAudio(false);
    }
  };

  const handleRunAnalysisImmediate = async (recId: string) => {
    setAnalyzing(true);
    try {
      await apiService.runAnalysis(recId);
      onNavigate('analysis', { recordingId: recId });
    } catch (err: any) {
      setError(`Analysis execution failed: ${err.message}`);
    } finally {
      setAnalyzing(false);
    }
  };

  // Move to next unrecorded location in current session
  const handleSelectNextLocation = () => {
    const unrecorded = locations.find((loc) => !recordedLocationsInSession.includes(loc.id));
    if (unrecorded) {
      setSelectedLocation(unrecorded.id);
    }
    setUploadedRecording(null);
    window.scrollTo({ top: 300, behavior: 'smooth' });
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Auscultation Intake & Audio Signal Feeding</h1>
          <p className="page-desc">
            Sequential biomedical workflow: Register patient record, then acquire and feed respiratory audio signals.
          </p>
        </div>
      </div>

      {/* --- STEP PROGRESS TRACKER --- */}
      <div className="step-tracker">
        <div className={`step-node ${currentStep === 1 ? 'active' : 'completed'}`} onClick={() => setCurrentStep(1)} style={{ cursor: 'pointer' }}>
          <div className="step-number">{currentStep > 1 ? '✓' : '1'}</div>
          <div>
            <div style={{ lineHeight: 1.2 }}>Patient Registration</div>
            <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>Anonymous clinical intake</div>
          </div>
        </div>

        <div className="step-separator" />

        <div className={`step-node ${currentStep === 2 ? 'active' : ''}`}>
          <div className="step-number">2</div>
          <div>
            <div style={{ lineHeight: 1.2 }}>Feed Audio Signal</div>
            <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>Stethoscope capture / WAV upload</div>
          </div>
        </div>

        <div className="step-separator" />

        <div className="step-node">
          <div className="step-number">3</div>
          <div>
            <div style={{ lineHeight: 1.2 }}>AI Mapping &amp; Analysis</div>
            <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>8-zone lung map &amp; report</div>
          </div>
        </div>
      </div>

      {/* Error Alert */}
      {error && (
        <div style={{
          background: '#fee2e2',
          border: '1px solid #ef4444',
          color: '#991b1b',
          padding: '0.75rem 1rem',
          borderRadius: '8px',
          marginBottom: '1.25rem',
          fontSize: '0.875rem',
          display: 'flex',
          alignItems: 'center',
          gap: '0.5rem'
        }}>
          <AlertCircle size={18} style={{ flexShrink: 0 }} />
          <span>{error}</span>
        </div>
      )}

      {/* =========================================================================
          STEP 1: PATIENT REGISTRATION & CLINICAL INTAKE
      ========================================================================== */}
      {currentStep === 1 && (
        <div className="card" style={{ maxWidth: '840px', margin: '0 auto' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem', borderBottom: '1px solid var(--border-color)', paddingBottom: '0.75rem' }}>
            <div className="card-title" style={{ margin: 0 }}>
              <UserPlus size={20} style={{ color: 'var(--accent-teal)' }} />
              <span>Step 1: Patient Auscultation Registration</span>
            </div>

            {/* Mode Toggle: New vs Existing */}
            <div style={{ display: 'flex', background: '#f1f5f9', padding: '3px', borderRadius: '8px', gap: '4px' }}>
              <button
                type="button"
                className={`btn btn-sm ${regMode === 'new' ? 'btn-primary' : ''}`}
                style={{ background: regMode === 'new' ? 'white' : 'transparent', color: regMode === 'new' ? 'var(--primary-dark)' : 'var(--text-muted)' }}
                onClick={() => setRegMode('new')}
              >
                <UserPlus size={13} />
                <span>New Patient</span>
              </button>
              <button
                type="button"
                className={`btn btn-sm ${regMode === 'existing' ? 'btn-primary' : ''}`}
                style={{ background: regMode === 'existing' ? 'white' : 'transparent', color: regMode === 'existing' ? 'var(--primary-dark)' : 'var(--text-muted)' }}
                onClick={() => setRegMode('existing')}
                disabled={patients.length === 0}
              >
                <Users size={13} />
                <span>Existing Patient ({patients.length})</span>
              </button>
            </div>
          </div>

          <form onSubmit={handleProceedFromRegistration}>
            {regMode === 'new' ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                {/* Row 1: Patient ID with Generator & Session Title */}
                <div className="form-row-2">
                  <div className="form-group" style={{ margin: 0 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.35rem' }}>
                      <label className="form-label" style={{ margin: 0 }}>Anonymous Patient Identifier *</label>
                      <button
                        type="button"
                        onClick={generateRandomId}
                        style={{ background: 'none', border: 'none', color: 'var(--accent-teal)', fontSize: '0.75rem', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '2px', fontWeight: 600 }}
                      >
                        <Sparkles size={11} />
                        <span>Auto-ID</span>
                      </button>
                    </div>
                    <input
                      type="text"
                      className="form-input"
                      placeholder="e.g. PAT-2024-001"
                      value={newPatientId}
                      onChange={(e) => setNewPatientId(e.target.value)}
                      required
                    />
                    <div style={{ fontSize: '0.725rem', color: 'var(--text-muted)', marginTop: '0.2rem' }}>
                      Privacy rule: Use anonymous alphanumeric code. No personal names.
                    </div>
                  </div>

                  <div className="form-group" style={{ margin: 0 }}>
                    <label className="form-label">Auscultation Session Title</label>
                    <input
                      type="text"
                      className="form-input"
                      placeholder="e.g. Baseline Chest Auscultation"
                      value={sessionNotes}
                      onChange={(e) => setSessionNotes(e.target.value)}
                    />
                  </div>
                </div>

                {/* Row 2: Subject Age Group & Examination Posture */}
                <div className="form-row-2">
                  <div className="form-group" style={{ margin: 0 }}>
                    <label className="form-label">Subject Cohort / Age Group</label>
                    <select
                      className="form-select"
                      value={ageGroup}
                      onChange={(e) => setAgeGroup(e.target.value)}
                    >
                      <option value="Adult (18-64)">Adult (18–64 years)</option>
                      <option value="Pediatric (<18)">Pediatric (&lt;18 years)</option>
                      <option value="Geriatric (65+)">Geriatric (65+ years)</option>
                      <option value="Unspecified">Unspecified / Research Volunteer</option>
                    </select>
                  </div>

                  <div className="form-group" style={{ margin: 0 }}>
                    <label className="form-label">Subject Posture During Auscultation</label>
                    <select
                      className="form-select"
                      value={subjectPosture}
                      onChange={(e) => setSubjectPosture(e.target.value)}
                    >
                      <option value="Sitting Upright">Sitting Upright (Standard)</option>
                      <option value="Supine / Lying Down">Supine / Lying Down</option>
                      <option value="Standing">Standing</option>
                    </select>
                  </div>
                </div>

                {/* Row 3: Optional Clinical / Auscultation Observation */}
                <div className="form-group" style={{ margin: 0 }}>
                  <label className="form-label">Clinical Observations &amp; Pre-exam Notes (Optional)</label>
                  <textarea
                    className="form-textarea"
                    rows={2}
                    placeholder="e.g. Patient reports mild shortness of breath; resting respiration rate 16 bpm"
                    value={clinicalNotes}
                    onChange={(e) => setClinicalNotes(e.target.value)}
                  />
                </div>
              </div>
            ) : (
              /* Existing Patient Selection Mode */
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                <div className="form-row-2">
                  <div className="form-group" style={{ margin: 0 }}>
                    <label className="form-label">Select Registered Patient *</label>
                    <select
                      className="form-select"
                      value={selectedPatientId}
                      onChange={(e) => setSelectedPatientId(e.target.value)}
                      required
                    >
                      <option value="">-- Choose Patient --</option>
                      {patients.map((p) => (
                        <option key={p.patient_id} value={p.patient_id}>
                          {p.patient_id} ({p.recording_count} recordings)
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="form-group" style={{ margin: 0 }}>
                    <label className="form-label">Select Recording Session</label>
                    <select
                      className="form-select"
                      value={selectedSessionId}
                      onChange={(e) => setSelectedSessionId(e.target.value)}
                    >
                      {sessions.map((s) => (
                        <option key={s.session_id} value={s.session_id}>
                          {s.session_id} ({new Date(s.created_at).toLocaleDateString()})
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>
            )}

            {/* Step 1 Submit Button */}
            <div style={{ marginTop: '1.5rem', display: 'flex', justifyContent: 'flex-end' }}>
              <button
                type="submit"
                className="btn btn-primary"
                style={{ padding: '0.75rem 1.75rem', fontSize: '0.95rem' }}
                disabled={submittingPatient}
              >
                <span>{submittingPatient ? 'Registering...' : 'Confirm Patient & Proceed to Feed Audio Signal'}</span>
                <ChevronRight size={18} />
              </button>
            </div>
          </form>
        </div>
      )}

      {/* =========================================================================
          STEP 2: FEEDING THE AUDIO SIGNAL
      ========================================================================== */}
      {currentStep === 2 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          {/* Active Patient Summary Banner */}
          <div className="patient-badge-card">
            <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
              <div style={{ background: 'var(--accent-teal)', color: '#0a192f', width: '38px', height: '38px', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Stethoscope size={20} />
              </div>
              <div>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>Active Auscultation Session</div>
                <div style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--primary-dark)' }}>
                  Patient: <span style={{ color: '#0284c7' }}>{selectedPatientId}</span> &bull; Session: <span style={{ fontFamily: 'monospace', fontSize: '0.95rem' }}>{selectedSessionId}</span>
                </div>
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
              <span className="badge badge-blue">
                {recordedLocationsInSession.length} / 8 Sites Mapped
              </span>
              <button
                className="btn btn-outline btn-sm"
                onClick={() => setCurrentStep(1)}
                title="Switch to another patient"
              >
                Switch Patient
              </button>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'minmax(340px, 480px) 1fr', gap: '1.5rem' }}>
            {/* Left Card: Anatomical Location & Audio Signal Input */}
            <div className="card">
              <div className="card-title">
                <Activity size={18} style={{ color: 'var(--accent-teal)' }} />
                <span>Step 2: Feed Respiratory Audio Signal</span>
              </div>

              <form onSubmit={handleFeedAudioSignal}>
                {/* 2A: Select Anatomical Location */}
                <div className="form-group">
                  <label className="form-label">1. Select Thoracic Auscultation Site *</label>
                  <select
                    className="form-select"
                    value={selectedLocation}
                    onChange={(e) => setSelectedLocation(e.target.value)}
                    required
                  >
                    <optgroup label="Anterior (Front View)">
                      {locations.filter((l) => l.view === 'anterior').map((loc) => (
                        <option key={loc.id} value={loc.id}>
                          {loc.name} {recordedLocationsInSession.includes(loc.id) ? '✓ (Recorded)' : ''}
                        </option>
                      ))}
                    </optgroup>
                    <optgroup label="Posterior (Back View)">
                      {locations.filter((l) => l.view === 'posterior').map((loc) => (
                        <option key={loc.id} value={loc.id}>
                          {loc.name} {recordedLocationsInSession.includes(loc.id) ? '✓ (Recorded)' : ''}
                        </option>
                      ))}
                    </optgroup>
                  </select>
                </div>

                {/* 2B: Audio Signal Source Selection */}
                <div className="form-group">
                  <label className="form-label">2. Audio Signal Feed Source *</label>
                  <div style={{ display: 'flex', background: '#f1f5f9', padding: '3px', borderRadius: '8px', gap: '4px' }}>
                    <button
                      type="button"
                      className={`btn btn-sm ${audioSource === 'upload' ? 'btn-primary' : ''}`}
                      style={{ flex: 1, background: audioSource === 'upload' ? 'white' : 'transparent', color: audioSource === 'upload' ? 'var(--primary-dark)' : 'var(--text-muted)' }}
                      onClick={() => setAudioSource('upload')}
                    >
                      <Upload size={14} />
                      <span>Upload WAV Audio</span>
                    </button>
                    <button
                      type="button"
                      className={`btn btn-sm ${audioSource === 'live' ? 'btn-primary' : ''}`}
                      style={{ flex: 1, background: audioSource === 'live' ? 'white' : 'transparent', color: audioSource === 'live' ? 'var(--primary-dark)' : 'var(--text-muted)' }}
                      onClick={() => setAudioSource('live')}
                    >
                      <Mic size={14} />
                      <span>Live Stethoscope / Mic</span>
                    </button>
                  </div>
                </div>

                {/* 2C: Source Input Interface */}
                {audioSource === 'upload' ? (
                  <div className="form-group">
                    <label className="form-label">Choose Audio Signal (.WAV) *</label>
                    <input
                      type="file"
                      accept=".wav,audio/wav"
                      className="form-input"
                      onChange={handleFileChange}
                    />
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: '0.25rem' }}>
                      Standard 16-bit PCM WAV (4000 Hz or higher, 2 to 120 seconds).
                    </div>
                  </div>
                ) : (
                  /* LIVE STETHOSCOPE CAPTURE */
                  <div style={{ background: '#f8fafc', padding: '1.25rem', borderRadius: '10px', border: '1px solid #e2e8f0', textAlign: 'center', marginBottom: '1rem' }}>
                    <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--primary-dark)', marginBottom: '0.2rem' }}>
                      Real-time Auscultation Capture
                    </div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginBottom: '1rem' }}>
                      Recommended: Hold sensor firmly against chest. Record for 4–8 seconds (2 breath cycles).
                    </div>

                    {!isRecording && !recordedBlob && (
                      <button
                        type="button"
                        className="btn btn-primary"
                        onClick={startLiveRecording}
                        style={{ padding: '0.75rem 1.5rem', borderRadius: '30px' }}
                      >
                        <Mic size={18} />
                        <span>Start Stethoscope Recording</span>
                      </button>
                    )}

                    {isRecording && (
                      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.75rem' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#ef4444', fontWeight: 700 }}>
                          <span className="status-dot error" style={{ width: '12px', height: '12px', animation: 'pulse 1s infinite' }} />
                          <span>RECORDING AUSCULTATION: {recordingSeconds}s</span>
                        </div>
                        <button
                          type="button"
                          className="btn btn-danger"
                          onClick={stopLiveRecording}
                          style={{ padding: '0.65rem 1.5rem', borderRadius: '30px' }}
                        >
                          <MicOff size={18} />
                          <span>Stop &amp; Review Signal</span>
                        </button>
                      </div>
                    )}

                    {recordedBlob && !isRecording && (
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', alignItems: 'center' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#10b981', fontWeight: 600, fontSize: '0.85rem' }}>
                          <CheckCircle size={16} />
                          <span>Captured {recordingSeconds}s of audio (16 kHz PCM)</span>
                        </div>
                        {recordedAudioUrl && (
                          <audio controls src={recordedAudioUrl} style={{ width: '100%', height: '36px' }} />
                        )}
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={startLiveRecording}
                        >
                          <RotateCcw size={14} />
                          <span>Re-record</span>
                        </button>
                      </div>
                    )}
                  </div>
                )}

                <button
                  type="submit"
                  className="btn btn-primary"
                  style={{ width: '100%', marginTop: '0.5rem', padding: '0.75rem' }}
                  disabled={uploadingAudio || (!selectedFile && !recordedBlob)}
                >
                  {uploadingAudio ? 'Validating & Feeding Signal...' : 'Feed Audio Signal & Validate'}
                </button>
              </form>
            </div>

            {/* Right Card: Validation Feedback & AI Classification Result */}
            <div className="card">
              <div className="card-title">
                <CheckCircle size={18} style={{ color: 'var(--accent-teal)' }} />
                <span>Signal Validation &amp; AI Classification</span>
              </div>

              {uploadedRecording ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
                  <div style={{
                    background: '#d1fae5',
                    border: '1px solid #10b981',
                    color: '#065f46',
                    padding: '0.85rem',
                    borderRadius: '8px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '0.6rem'
                  }}>
                    <CheckCircle size={20} />
                    <div>
                      <strong>Audio Signal Successfully Fed!</strong>
                      <div style={{ fontSize: '0.8rem' }}>
                        Assigned Recording ID: <code>{uploadedRecording.recording_id}</code>
                      </div>
                    </div>
                  </div>

                  {/* Signal Parameters Grid */}
                  <div className="card" style={{ background: '#f8fafc', padding: '0.85rem' }}>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.6rem', fontSize: '0.825rem' }}>
                      <div>
                        <span style={{ color: 'var(--text-muted)' }}>Location:</span><br />
                        <strong>{uploadedRecording.recording_location.replace(/_/g, ' ')}</strong>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-muted)' }}>Sampling Rate:</span><br />
                        <strong>{uploadedRecording.sampling_rate} Hz</strong>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-muted)' }}>Duration:</span><br />
                        <strong>{uploadedRecording.duration_seconds}s</strong>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-muted)' }}>Quality Flag:</span><br />
                        <span className={`badge ${uploadedRecording.quality_status === 'acceptable' ? 'badge-green' : 'badge-orange'}`}>
                          {uploadedRecording.quality_status}
                        </span>
                      </div>
                    </div>

                    {uploadedRecording.quality_notes && (
                      <div style={{ marginTop: '0.6rem', fontSize: '0.775rem', color: '#64748b' }}>
                        {uploadedRecording.quality_notes}
                      </div>
                    )}
                  </div>

                  {/* Actions: Run Analysis & Next Location */}
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
                    <button
                      className="btn btn-primary"
                      onClick={() => handleRunAnalysisImmediate(uploadedRecording.recording_id)}
                      disabled={analyzing}
                      style={{ padding: '0.75rem' }}
                    >
                      <ArrowRight size={16} />
                      <span>{analyzing ? 'Extracting Features & Classifying...' : 'Run ML Analysis & View Spectrum'}</span>
                    </button>

                    <div style={{ display: 'flex', gap: '0.5rem' }}>
                      <button
                        className="btn btn-outline"
                        style={{ flex: 1 }}
                        onClick={handleSelectNextLocation}
                      >
                        <span>+ Feed Next Lung Location</span>
                      </button>

                      <button
                        className="btn btn-secondary"
                        onClick={() => onNavigate('lung-map', { sessionId: uploadedRecording.session_id })}
                      >
                        View on Lung Map
                      </button>
                    </div>
                  </div>
                </div>
              ) : (
                <div style={{ textAlign: 'center', padding: '3.5rem 1rem', color: 'var(--text-muted)' }}>
                  <FileAudio size={42} style={{ margin: '0 auto 0.75rem', color: '#94a3b8' }} />
                  <p style={{ fontWeight: 600 }}>Ready to receive audio signal</p>
                  <p style={{ fontSize: '0.8rem', marginTop: '0.25rem' }}>
                    Select an anatomical site on the left, feed audio via stethoscope or WAV file, and click Submit.
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
