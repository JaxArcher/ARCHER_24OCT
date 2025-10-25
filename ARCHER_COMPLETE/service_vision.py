"""
ARCHER Vision Microservice
Runs in separate venv_vision environment
Provides REST API for gesture recognition and face detection
"""

from flask import Flask, request, jsonify
import cv2
import mediapipe as mp
import numpy as np
import base64

app = Flask(__name__)

# Initialize MediaPipe
print("👁️ Initializing vision models...")
mp_hands = mp.solutions.hands
mp_face = mp.solutions.face_detection
hands = None
face_detection = None

def init_hands():
    global hands
    if hands is None:
        hands = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.5
        )
        print("✅ Hand tracking initialized")

def init_face():
    global face_detection
    if face_detection is None:
        face_detection = mp_face.FaceDetection(
            min_detection_confidence=0.5
        )
        print("✅ Face detection initialized")

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'vision'})

@app.route('/gesture', methods=['POST'])
def detect_gesture():
    """
    Detect hand gestures from image
    POST /gesture
    {
        "image": "base64_encoded_image"
    }
    """
    data = request.json
    image_data = data.get('image', '')
    
    if not image_data:
        return jsonify({'error': 'No image provided'}), 400
    
    try:
        init_hands()
        
        # Decode base64 image
        image_bytes = base64.b64decode(image_data)
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Convert BGR to RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Process
        results = hands.process(image_rgb)
        
        gestures = []
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                # Simple gesture detection
                gesture = classify_gesture(hand_landmarks)
                gestures.append(gesture)
        
        return jsonify({
            'status': 'success',
            'gestures': gestures,
            'hands_detected': len(gestures)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/face', methods=['POST'])
def detect_face():
    """
    Detect faces from image
    POST /face
    {
        "image": "base64_encoded_image"
    }
    """
    data = request.json
    image_data = data.get('image', '')
    
    if not image_data:
        return jsonify({'error': 'No image provided'}), 400
    
    try:
        init_face()
        
        # Decode base64 image
        image_bytes = base64.b64decode(image_data)
        nparr = np.frombuffer(image_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Convert BGR to RGB
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Process
        results = face_detection.process(image_rgb)
        
        faces = []
        if results.detections:
            for detection in results.detections:
                bbox = detection.location_data.relative_bounding_box
                faces.append({
                    'x': bbox.xmin,
                    'y': bbox.ymin,
                    'width': bbox.width,
                    'height': bbox.height,
                    'confidence': detection.score[0]
                })
        
        return jsonify({
            'status': 'success',
            'faces': faces,
            'faces_detected': len(faces)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def classify_gesture(hand_landmarks):
    """
    Simple gesture classification
    Returns: thumbs_up, palm_stop, peace, point, fist, open_hand
    """
    landmarks = hand_landmarks.landmark
    
    # Get key points
    thumb_tip = landmarks[4]
    index_tip = landmarks[8]
    middle_tip = landmarks[12]
    ring_tip = landmarks[16]
    pinky_tip = landmarks[20]
    
    thumb_ip = landmarks[3]
    index_pip = landmarks[6]
    middle_pip = landmarks[10]
    ring_pip = landmarks[14]
    pinky_pip = landmarks[18]
    
    # Count extended fingers
    extended = []
    
    # Thumb (different logic)
    if thumb_tip.x < thumb_ip.x:  # Assuming right hand
        extended.append('thumb')
    
    # Other fingers
    if index_tip.y < index_pip.y:
        extended.append('index')
    if middle_tip.y < middle_pip.y:
        extended.append('middle')
    if ring_tip.y < ring_pip.y:
        extended.append('ring')
    if pinky_tip.y < pinky_pip.y:
        extended.append('pinky')
    
    # Classify gestures
    num_extended = len(extended)
    
    if num_extended == 0:
        return 'fist'
    elif num_extended == 1:
        if 'thumb' in extended:
            return 'thumbs_up'
        elif 'index' in extended:
            return 'point'
    elif num_extended == 2 and 'index' in extended and 'middle' in extended:
        return 'peace'
    elif num_extended == 5:
        return 'open_hand'
    elif num_extended >= 4:
        return 'palm_stop'
    else:
        return 'unknown'

if __name__ == '__main__':
    print("=" * 60)
    print("ARCHER VISION MICROSERVICE")
    print("=" * 60)
    print("Starting Vision service on http://localhost:5003")
    print("Endpoints:")
    print("  GET  /health   - Health check")
    print("  POST /gesture  - Detect hand gestures")
    print("  POST /face     - Detect faces")
    print("=" * 60)
    print("Gestures: thumbs_up, palm_stop, peace, point, fist, open_hand")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=5003, debug=False)
