import os
import sys
from pathlib import Path
from collections import Counter
import soundfile as sf

def main():
    data_dir = Path(r"C:\lung project\smart-lung-mapping\backend\data\training_audio")
    files = sorted(list(data_dir.glob("*.wav")))
    print(f"Total WAV files found in training_audio: {len(files)}")
    
    sound_counter = Counter()
    disease_counter = Counter()
    location_counter = Counter()
    sex_counter = Counter()
    age_counter = Counter()
    
    malformed_names = []
    parsed_records = []
    
    for f in files:
        stem = f.stem
        # Filename pattern: BP1_Asthma,I E W,P L L,70,M
        # Comma separated
        parts = [p.strip() for p in stem.split(",")]
        if len(parts) >= 5:
            rec_disease = parts[0]
            sound_label = parts[1]
            loc_label = parts[2]
            age_str = parts[3]
            sex_str = parts[4]
            
            if "_" in rec_disease:
                patient_id, disease = rec_disease.split("_", 1)
            else:
                patient_id = rec_disease
                disease = "Unknown"
                
            sound_counter[sound_label] += 1
            disease_counter[disease] += 1
            location_counter[loc_label] += 1
            sex_counter[sex_str] += 1
            
            parsed_records.append({
                "filename": f.name,
                "patient_id": patient_id,
                "disease": disease,
                "sound_label": sound_label,
                "location": loc_label,
                "age": age_str,
                "sex": sex_str
            })
        else:
            malformed_names.append((f.name, stem))
            
    print("\n--- Sound Labels in Dataset ---")
    for s, count in sound_counter.most_common():
        print(f"  '{s}': {count}")
        
    print("\n--- Disease Labels in Dataset ---")
    for d, count in disease_counter.most_common():
        print(f"  '{d}': {count}")
        
    print("\n--- Location Labels in Dataset ---")
    for l, count in location_counter.most_common():
        print(f"  '{l}': {count}")
        
    print(f"\n--- Malformed Filenames: {len(malformed_names)} ---")
    for m in malformed_names:
        print(f"  {m}")
        
    # Check audio formats of first 5 files
    print("\n--- Sample Audio File Properties ---")
    for r in parsed_records[:5]:
        fp = data_dir / r["filename"]
        try:
            info = sf.info(str(fp))
            print(f"  {r['filename']} -> SR: {info.samplerate} Hz, Dur: {info.duration:.2f}s, Ch: {info.channels}, Subtype: {info.subtype}")
        except Exception as e:
            print(f"  {r['filename']} -> Error reading info: {e}")

if __name__ == "__main__":
    main()

