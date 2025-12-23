from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import cv2
import mediapipe as mp
import numpy as np
import time
import base64
from collections import deque

app = Flask(__name__)
CORS(app)

# Initialize MediaPipe Face Mesh
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5,
    refine_landmarks=True
)

# Global variables
suspicious_events = []
session_start_time = None
current_state = "NORMAL"
state_start_time = None

# Thresholds
THRESHOLD_YAW = 25
THRESHOLD_PITCH = 20
SUSPICIOUS_DURATION = 2

class HeadPoseDetector:
    """Deteksi pose kepala dari face landmarks"""
    
    @staticmethod
    def calculate_head_pose(landmarks, image_shape):
        """Hitung pose kepala (pitch, yaw, roll) dari landmarks"""
        h, w = image_shape[:2]
        
        # 3D model points
        model_points = np.array([
            (0.0, 0.0, 0.0),             # Nose tip
            (0.0, -330.0, -65.0),        # Chin
            (-225.0, 170.0, -135.0),     # Left eye
            (225.0, 170.0, -135.0),      # Right eye
            (-150.0, -150.0, -125.0),    # Left Mouth
            (150.0, -150.0, -125.0)      # Right Mouth
        ])
        
        # 2D image points dari MediaPipe landmarks
        image_points = np.array([
            (landmarks[1].x * w, landmarks[1].y * h),
            (landmarks[152].x * w, landmarks[152].y * h),
            (landmarks[263].x * w, landmarks[263].y * h),
            (landmarks[33].x * w, landmarks[33].y * h),
            (landmarks[287].x * w, landmarks[287].y * h),
            (landmarks[57].x * w, landmarks[57].y * h)
        ], dtype="double")
        
        # Camera matrix
        focal_length = w
        center = (w/2, h/2)
        camera_matrix = np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype="double")
        
        dist_coeffs = np.zeros((4,1))
        
        # Solve PnP
        success, rotation_vector, translation_vector = cv2.solvePnP(
            model_points, image_points, camera_matrix, dist_coeffs,
            flags=cv2.SOLVEPNP_ITERATIVE
        )
        
        if not success:
            return 0, 0, 0
        
        # Convert to rotation matrix
        rotation_mat, _ = cv2.Rodrigues(rotation_vector)
        pose_mat = cv2.hconcat((rotation_mat, translation_vector))
        
        # Get Euler angles
        _, _, _, _, _, _, euler_angles = cv2.decomposeProjectionMatrix(pose_mat)
        
        pitch = euler_angles[0][0]
        yaw = euler_angles[1][0]
        roll = euler_angles[2][0]
        
        return pitch, yaw, roll

class BehaviorAnalyzer:
    """Analisis perilaku dari pose kepala"""
    
    @staticmethod
    def analyze_behavior(pitch, yaw, roll):
        global current_state, state_start_time, suspicious_events
        
        suspicious = False
        reason = ""
        severity = 0
        
        # Deteksi menoleh
        if abs(yaw) > THRESHOLD_YAW:
            direction = "KIRI" if yaw < 0 else "KANAN"
            suspicious = True
            reason = f"Menoleh ke {direction}"
            severity = min(abs(yaw) * 1.5, 100)
        
        # Deteksi menunduk
        if pitch > THRESHOLD_PITCH:
            suspicious = True
            reason = "Menunduk terlalu rendah"
            severity = min(abs(pitch) * 2, 100)
        
        # Kombinasi (lebih mencurigakan)
        if abs(yaw) > THRESHOLD_YAW and abs(pitch) > THRESHOLD_PITCH:
            suspicious = True
            reason = "Gerakan mencurigakan (kombinasi)"
            severity = min((abs(yaw) + abs(pitch)) * 1.5, 100)
        
        current_time = time.time()
        
        # Track durasi
        if suspicious:
            if current_state == "NORMAL":
                current_state = "SUSPICIOUS"
                state_start_time = current_time
            else:
                duration = current_time - state_start_time
                if duration >= SUSPICIOUS_DURATION:
                    event = {
                        'id': int(current_time * 1000),
                        'timestamp': time.strftime('%H:%M:%S'),
                        'date': time.strftime('%Y-%m-%d'),
                        'reason': reason,
                        'duration': round(duration, 2),
                        'severity': int(severity),
                        'pitch': round(pitch, 2),
                        'yaw': round(yaw, 2),
                        'roll': round(roll, 2),
                        'raw_time': current_time
                    }
                    
                    # Avoid duplicate (dalam 2 detik)
                    if not suspicious_events or (current_time - suspicious_events[-1].get('raw_time', 0)) > 2:
                        suspicious_events.append(event)
                        return event
        else:
            current_state = "NORMAL"
            state_start_time = None
        
        return None

# ==================== ROUTES ====================

@app.route('/')
def index():
    """Halaman utama"""
    return render_template('index.html')

@app.route('/api/process-frame', methods=['POST'])
def process_frame():
    """Process frame dari webcam"""
    try:
        data = request.json
        
        # Decode base64 image
        image_data = data['frame'].split(',')[1]
        image_bytes = base64.b64decode(image_data)
        nparr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return jsonify({'error': 'Invalid frame'}), 400
        
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process dengan MediaPipe
        results = face_mesh.process(rgb_frame)
        
        response_data = {
            'face_detected': False,
            'head_pose': None,
            'suspicious_event': None,
            'status': 'normal'
        }
        
        if results.multi_face_landmarks:
            landmarks = results.multi_face_landmarks[0].landmark
            
            # Hitung head pose
            pitch, yaw, roll = HeadPoseDetector.calculate_head_pose(landmarks, frame.shape)
            
            response_data['face_detected'] = True
            response_data['head_pose'] = {
                'pitch': round(pitch, 2),
                'yaw': round(yaw, 2),
                'roll': round(roll, 2)
            }
            
            # Analyze behavior
            event = BehaviorAnalyzer.analyze_behavior(pitch, yaw, roll)
            
            if event:
                response_data['suspicious_event'] = event
                response_data['status'] = 'suspicious'
        
        return jsonify(response_data)
    
    except Exception as e:
        print(f"Error processing frame: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/start-session', methods=['POST'])
def start_session():
    """Mulai session monitoring"""
    global session_start_time, suspicious_events, current_state, state_start_time
    
    session_start_time = time.time()
    suspicious_events = []
    current_state = "NORMAL"
    state_start_time = None
    
    return jsonify({
        'status': 'success',
        'message': 'Session started',
        'start_time': time.strftime('%H:%M:%S')
    })

@app.route('/api/stop-session', methods=['POST'])
def stop_session():
    """Stop session monitoring"""
    global session_start_time
    
    duration = 0
    if session_start_time:
        duration = time.time() - session_start_time
    
    return jsonify({
        'status': 'success',
        'message': 'Session stopped',
        'duration': round(duration, 2),
        'total_events': len(suspicious_events)
    })

@app.route('/api/get-history', methods=['GET'])
def get_history():
    """Ambil history events"""
    return jsonify({
        'events': suspicious_events,
        'total_events': len(suspicious_events)
    })

@app.route('/api/get-statistics', methods=['GET'])
def get_statistics():
    """Ambil statistik"""
    if not suspicious_events:
        return jsonify({
            'total_events': 0,
            'average_severity': 0,
            'session_duration': 0,
            'most_common_behavior': None,
            'behavior_breakdown': {}
        })
    
    # Hitung rata-rata severity
    total_severity = sum(e['severity'] for e in suspicious_events)
    avg_severity = total_severity / len(suspicious_events)
    
    # Hitung session duration
    duration = 0
    if session_start_time:
        duration = time.time() - session_start_time
    
    # Hitung behavior breakdown
    behaviors = {}
    for event in suspicious_events:
        behavior = event['reason'].split('(')[0].strip()
        behaviors[behavior] = behaviors.get(behavior, 0) + 1
    
    # Most common behavior
    most_common = None
    if behaviors:
        most_common = max(behaviors.items(), key=lambda x: x[1])
        most_common = {'behavior': most_common[0], 'count': most_common[1]}
    
    return jsonify({
        'total_events': len(suspicious_events),
        'average_severity': round(avg_severity, 2),
        'session_duration': round(duration, 2),
        'most_common_behavior': most_common,
        'behavior_breakdown': behaviors
    })

@app.route('/api/clear-history', methods=['POST'])
def clear_history():
    """Hapus semua history"""
    global suspicious_events
    suspicious_events = []
    
    return jsonify({
        'status': 'success',
        'message': 'History cleared'
    })

# ==================== MAIN ====================

if __name__ == '__main__':
    print("=" * 70)
    print("🚀 SISTEM DETEKSI MENCONTEK - SERVER STARTING")
    print("=" * 70)
    print("📱 Buka browser dan akses: http://localhost:5000")
    print("📹 Pastikan kamera/webcam sudah terhubung")
    print("⚙️  Server berjalan di port 5000")
    print("=" * 70)
    print()
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)