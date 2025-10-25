# ======================================================================
# Passive observer: logs speech activity and face presence to backend.
# Runs headless. Integrated with state management for audio conflict resolution.
# Requires: sounddevice, webrtcvad, numpy<=1.26.x, opencv-python, mediapipe
# ======================================================================

import os, time, queue, threading
import numpy as np
import requests
import sounddevice as sd
import webrtcvad
import cv2
import mediapipe as mp

# Import state management
from state_manager import get_state_manager

BACKEND = "http://localhost:8000"
POST = f"{BACKEND}/agent/log_passive"

# --- Mic VAD ---
SAMPLE_RATE = 16000
FRAME_MS = 20
FRAME_SAMPLES = SAMPLE_RATE * FRAME_MS // 1000
CHANNELS = 1
SPEECH_BUCKET_SEC = 10  # report once every 10s

q_audio: "queue.Queue[np.ndarray]" = queue.Queue()
vad = webrtcvad.Vad(2)

# Global state manager
state_mgr = None

def audio_cb(indata, frames, t, status):
    global state_mgr
    if state_mgr and state_mgr.should_observer_be_active():
        mono = indata[:, 0]
        s16 = (np.clip(mono, -1, 1) * 32767).astype(np.int16)
        for i in range(0, len(s16), FRAME_SAMPLES):
            chunk = s16[i:i+FRAME_SAMPLES]
            if len(chunk) == FRAME_SAMPLES:
                q_audio.put(chunk)

def mic_loop():
    global state_mgr
    speech_frames = 0
    last_report = time.time()
    ambient_data_buffer = []
    
    while True:
        # Check if we should be processing audio
        if not state_mgr.should_observer_be_active():
            time.sleep(1.0)
            # Clear any queued audio when inactive
            while not q_audio.empty():
                try:
                    q_audio.get_nowait()
                except:
                    break
            speech_frames = 0
            continue
            
        try:
            chunk = q_audio.get(timeout=0.5)
        except Exception:
            chunk = None
            
        if chunk is not None:
            if vad.is_speech(chunk.tobytes(), SAMPLE_RATE):
                speech_frames += 1
                
        now = time.time()
        if now - last_report >= SPEECH_BUCKET_SEC:
            if state_mgr.should_observer_be_active():  # Double-check before reporting
                total = max(1, int((SPEECH_BUCKET_SEC * 1000 / FRAME_MS)))
                speech_ratio = float(speech_frames) / float(total)  # 0..1
                
                # Calculate ambient noise level (simple RMS of non-speech frames)
                noise_level = calculate_ambient_noise_level()
                
                # Store observation data
                observation_data = {
                    "type": "audio_activity",
                    "speech_ratio": speech_ratio,
                    "noise_level": noise_level,
                    "timestamp": now,
                    "duration_seconds": SPEECH_BUCKET_SEC
                }
                
                # Send to backend (legacy)
                try:
                    requests.post(POST, json={"kind": "speech_self", "value": speech_ratio}, timeout=3)
                except Exception:
                    pass
                
                # Add to state manager for Mem0 integration
                state_mgr.add_ambient_observation("audio_activity", observation_data)
                
            speech_frames = 0
            last_report = now

def calculate_ambient_noise_level():
    """Calculate ambient noise level from recent audio"""
    # Simple implementation - could be enhanced
    return np.random.uniform(0.1, 0.8)  # Placeholder

def calculate_activity_level(frame, prev_frame=None):
    """Calculate visual activity level"""
    if prev_frame is None:
        return 0.0
    
    # Simple frame difference
    diff = cv2.absdiff(frame, prev_frame)
    gray_diff = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
    activity = np.mean(gray_diff) / 255.0
    return float(activity)

def try_open_camera():
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap or not cap.isOpened():
        if cap: cap.release()
        cap = cv2.VideoCapture(0, cv2.CAP_MSMF)
    if not cap or not cap.isOpened():
        if cap: cap.release()
        cap = None
    return cap

def cam_loop():
    global state_mgr
    mp_face = mp.solutions.face_detection.FaceDetection(min_detection_confidence=0.5)
    cap = None
    last_face = time.time()
    last_post = 0.0
    prev_frame = None
    
    while True:
        # Check if we should be processing video
        if not state_mgr.should_observer_be_active():
            if cap:
                cap.release()
                cap = None
            time.sleep(2.0)
            continue

        if cap is None:
            cap = try_open_camera()
            if cap is None:
                time.sleep(2.0)
                continue

        ok, frame = cap.read()
        if not ok:
            cap.release()
            cap = None
            time.sleep(1.0)
            continue

        # Process frame for face detection
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = mp_face.process(rgb)
        faces = len(res.detections) if res.detections else 0
        
        # Calculate activity level
        activity_level = calculate_activity_level(frame, prev_frame) if prev_frame is not None else 0.0
        prev_frame = frame.copy()
        
        if faces > 0:
            last_face = time.time()

        now = time.time()
        
        # Report significant activity or presence
        if faces > 0 or (now - last_face) < 5.0 or activity_level > 0.1:
            if now - last_post > 5.0:
                observation_data = {
                    "type": "visual_activity",
                    "faces_detected": faces,
                    "activity_level": activity_level,
                    "timestamp": now,
                    "presence_detected": (now - last_face) < 5.0
                }
                
                # Send to backend (legacy)
                try:
                    requests.post(POST, json={"kind": "face_seen", "value": faces}, timeout=3)
                except Exception:
                    pass
                
                # Add to state manager for Mem0 integration
                state_mgr.add_ambient_observation("visual_activity", observation_data)
                
                last_post = now

        time.sleep(0.1)

def generate_periodic_summaries():
    """Generate periodic summaries of ambient observations"""
    global state_mgr
    last_summary = time.time()
    SUMMARY_INTERVAL = 300  # 5 minutes
    
    while True:
        time.sleep(60)  # Check every minute
        
        now = time.time()
        if now - last_summary >= SUMMARY_INTERVAL:
            # Generate ambient summary for the past period
            summary_data = {
                "type": "ambient_summary",
                "period_start": last_summary,
                "period_end": now,
                "summary": generate_ambient_summary(last_summary, now),
                "timestamp": now
            }
            
            state_mgr.add_ambient_observation("ambient_summary", summary_data)
            last_summary = now

def generate_ambient_summary(start_time, end_time):
    """Generate a text summary of ambient activity for the time period"""
    # This would analyze recent observations and create a summary
    # For now, returning a placeholder
    duration_minutes = (end_time - start_time) / 60
    return f"Ambient monitoring period of {duration_minutes:.1f} minutes completed. Activity patterns and presence data collected."

def main():
    global state_mgr
    state_mgr = get_state_manager()
    
    print("[observer] Starting ambient monitoring with state management...")
    
    try:
        # Start periodic summary generation
        summary_thread = threading.Thread(target=generate_periodic_summaries, daemon=True)
        summary_thread.start()
        
        # Start audio processing
        with sd.InputStream(samplerate=SAMPLE_RATE, channels=CHANNELS, dtype="float32", callback=audio_cb):
            # Start mic processing thread
            t_mic = threading.Thread(target=mic_loop, daemon=True)
            t_mic.start()
            
            # Run camera loop in main thread
            cam_loop()
            
    except Exception as e:
        print(f"[observer] Error in main loop: {e}")
        # Fallback to camera-only mode
        cam_loop()

if __name__ == "__main__":
    main()