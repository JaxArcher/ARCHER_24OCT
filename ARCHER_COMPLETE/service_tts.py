"""
ARCHER TTS Microservice
Runs in separate venv_tts environment
Provides REST API for text-to-speech
"""

from flask import Flask, request, jsonify, send_file
import io
import numpy as np
import soundfile as sf
from TTS.api import TTS
import os

app = Flask(__name__)

# Initialize TTS model
print("🎤 Loading TTS model...")
tts = None

def init_tts():
    global tts
    if tts is None:
        try:
            # Use Coqui TTS VITS model (fast and good quality)
            tts = TTS(model_name="tts_models/en/ljspeech/vits", gpu=True)
            print("✅ TTS model loaded on GPU")
        except:
            tts = TTS(model_name="tts_models/en/ljspeech/vits", gpu=False)
            print("✅ TTS model loaded on CPU")

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'tts'})

@app.route('/speak', methods=['POST'])
def speak():
    """
    Generate speech from text
    POST /speak
    {
        "text": "Hello world",
        "return_audio": true/false  # if false, saves to file
    }
    """
    data = request.json
    text = data.get('text', '')
    return_audio = data.get('return_audio', True)
    
    if not text:
        return jsonify({'error': 'No text provided'}), 400
    
    try:
        init_tts()
        
        # Generate audio
        wav = tts.tts(text)
        wav_array = np.array(wav)
        
        if return_audio:
            # Return audio file
            audio_io = io.BytesIO()
            sf.write(audio_io, wav_array, 22050, format='WAV')
            audio_io.seek(0)
            return send_file(audio_io, mimetype='audio/wav')
        else:
            # Save to file
            output_path = f"output_{hash(text)}.wav"
            sf.write(output_path, wav_array, 22050)
            return jsonify({'status': 'success', 'file': output_path})
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/voices', methods=['GET'])
def list_voices():
    """List available voices"""
    return jsonify({
        'voices': [
            'en/ljspeech/vits',
            'en/vctk/vits',
            'en/jenny/jenny'
        ]
    })

if __name__ == '__main__':
    print("=" * 60)
    print("ARCHER TTS MICROSERVICE")
    print("=" * 60)
    print("Starting TTS service on http://localhost:5001")
    print("Endpoints:")
    print("  GET  /health  - Health check")
    print("  POST /speak   - Generate speech")
    print("  GET  /voices  - List voices")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5001, debug=False)
