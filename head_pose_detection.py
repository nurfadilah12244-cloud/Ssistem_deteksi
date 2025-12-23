import cv2
import mediapipe as mp
import numpy as np
from collections import deque
import time

class HeadPoseDetector:
    def __init__(self):
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # Buffer untuk tracking gerakan
        self.head_positions = deque(maxlen=30)
        self.suspicious_events = []
        
    def calculate_head_pose(self, landmarks, image_shape):
        # Ambil landmark key points
        # 33: dahi, 263: mata kanan, 93: mata kiri, 
        # 61: hidung, 199: dagu
        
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
        
        # 2D image points dari landmarks
        image_points = np.array([
            (landmarks[1].x * w, landmarks[1].y * h),      # Nose
            (landmarks[152].x * w, landmarks[152].y * h),  # Chin
            (landmarks[263].x * w, landmarks[263].y * h),  # Left eye
            (landmarks[33].x * w, landmarks[33].y * h),    # Right eye
            (landmarks[287].x * w, landmarks[287].y * h),  # Left mouth
            (landmarks[57].x * w, landmarks[57].y * h)     # Right mouth
        ], dtype="double")
        
        # Camera internals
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
            model_points, image_points, camera_matrix, dist_coeffs
        )
        
        # Convert rotation vector to euler angles
        rotation_mat, _ = cv2.Rodrigues(rotation_vector)
        pose_mat = cv2.hconcat((rotation_mat, translation_vector))
        _, _, _, _, _, _, euler_angles = cv2.decomposeProjectionMatrix(pose_mat)
        
        pitch = euler_angles[0][0]
        yaw = euler_angles[1][0]
        roll = euler_angles[2][0]
        
        return pitch, yaw, roll