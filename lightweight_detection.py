import cv2
import numpy as np
import time
import logging
from typing import Tuple, List, Dict, Optional
from collections import deque

logger = logging.getLogger(__name__)

class LightweightDetector:
    def __init__(self):
        """Initialize lightweight detector with OpenCV's built-in cascades"""
        try:
            # Use OpenCV's built-in Haar cascades (much smaller and faster than dlib)
            self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            self.eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
            
            # Detection parameters for performance optimization
            self.scale_factor = 1.1
            self.min_neighbors = 4
            self.min_face_size = (50, 50)
            self.max_face_size = (300, 300)
            
            # Tracking variables for stability
            self.face_history = deque(maxlen=5)  # Keep last 5 detections for stability
            self.blink_counter = 0
            self.last_eye_state = True  # True = open, False = closed
            self.blink_threshold = 0.6  # Threshold for eye closure detection
            
            # Performance tracking
            self.frame_count = 0
            self.detection_times = deque(maxlen=30)
            
            logger.info("Lightweight detector initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize detector: {e}")
            raise

    def detect_faces(self, frame: np.ndarray) -> Tuple[int, List]:
        """
        Fast face detection using Haar cascades
        Returns: (face_count, faces_list)
        """
        start_time = time.time()
        
        try:
            # Convert to grayscale for faster processing
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Resize frame for faster detection (process at lower resolution)
            height, width = gray.shape
            scale = 0.5  # Process at half resolution for speed
            small_gray = cv2.resize(gray, (int(width * scale), int(height * scale)))
            
            # Detect faces
            faces_small = self.face_cascade.detectMultiScale(
                small_gray,
                scaleFactor=self.scale_factor,
                minNeighbors=self.min_neighbors,
                minSize=(int(self.min_face_size[0] * scale), int(self.min_face_size[1] * scale)),
                maxSize=(int(self.max_face_size[0] * scale), int(self.max_face_size[1] * scale)),
                flags=cv2.CASCADE_SCALE_IMAGE
            )
            
            # Scale back to original resolution
            faces = []
            for (x, y, w, h) in faces_small:
                x, y, w, h = int(x/scale), int(y/scale), int(w/scale), int(h/scale)
                faces.append((x, y, w, h))
            
            # Stabilize detection using history
            stable_faces = self._stabilize_faces(faces)
            
            # Draw face rectangles
            for (x, y, w, h) in stable_faces:
                # Draw modern corner-style rectangle
                self._draw_face_corners(frame, x, y, w, h)
            
            # Record performance
            detection_time = time.time() - start_time
            self.detection_times.append(detection_time)
            self.frame_count += 1
            
            return len(stable_faces), stable_faces
            
        except Exception as e:
            logger.error(f"Face detection error: {e}")
            return 0, []

    def detect_blinks(self, frame: np.ndarray, faces: List) -> Tuple[str, int]:
        """
        Lightweight blink detection using eye cascade
        Returns: (status_string, blink_count)
        """
        if not faces:
            return "No face detected", self.blink_counter
        
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            for (x, y, w, h) in faces:
                # Region of interest for eyes (upper half of face)
                roi_gray = gray[y:y+int(h*0.6), x:x+w]
                roi_color = frame[y:y+int(h*0.6), x:x+w]
                
                # Detect eyes in face region
                eyes = self.eye_cascade.detectMultiScale(
                    roi_gray,
                    scaleFactor=1.1,
                    minNeighbors=3,
                    minSize=(20, 20),
                    maxSize=(80, 80)
                )
                
                # Simple blink detection based on number of detected eyes
                current_eye_state = len(eyes) >= 2  # True if both eyes detected
                
                # Detect blink transition (open -> closed -> open)
                if self.last_eye_state and not current_eye_state:
                    # Eyes just closed
                    pass
                elif not self.last_eye_state and current_eye_state:
                    # Eyes just opened - count as blink
                    self.blink_counter += 1
                
                self.last_eye_state = current_eye_state
                
                # Draw eye rectangles
                for (ex, ey, ew, eh) in eyes:
                    cv2.rectangle(roi_color, (ex, ey), (ex+ew, ey+eh), (0, 255, 0), 1)
                
                # Display blink status
                status = f"Eyes: {len(eyes)}, Blinks: {self.blink_counter}"
                cv2.putText(frame, status, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
                
                return "Blink" if not current_eye_state else "No Blink", self.blink_counter
            
            return "No eyes detected", self.blink_counter
            
        except Exception as e:
            logger.error(f"Blink detection error: {e}")
            return "Detection error", self.blink_counter

    def detect_head_pose(self, frame: np.ndarray, faces: List) -> str:
        """
        Simple head pose estimation based on face position in frame
        """
        if not faces:
            return "No face detected"
        
        try:
            height, width = frame.shape[:2]
            
            for (x, y, w, h) in faces:
                # Calculate face center
                face_center_x = x + w // 2
                face_center_y = y + h // 2
                
                # Calculate relative position
                rel_x = face_center_x / width
                rel_y = face_center_y / height
                
                # Simple pose estimation
                if rel_x < 0.3:
                    return "Looking right"
                elif rel_x > 0.7:
                    return "Looking left"
                elif rel_y < 0.3:
                    return "Looking up"
                elif rel_y > 0.7:
                    return "Looking down"
                else:
                    return "Looking center"
            
            return "Face detected"
            
        except Exception as e:
            logger.error(f"Head pose detection error: {e}")
            return "Detection error"

    def detect_objects(self, frame: np.ndarray) -> List[str]:
        """
        Lightweight object detection using basic computer vision techniques
        Instead of YOLO, use simple methods for common objects
        """
        try:
            objects = []
            
            # Simple phone detection using edge detection and contour analysis
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Look for rectangular objects that might be phones/books
            for contour in contours:
                area = cv2.contourArea(contour)
                if 1000 < area < 50000:  # Reasonable size range
                    # Check if contour is roughly rectangular
                    epsilon = 0.02 * cv2.arcLength(contour, True)
                    approx = cv2.approxPolyDP(contour, epsilon, True)
                    
                    if len(approx) == 4:  # Rectangular shape
                        # Calculate aspect ratio
                        x, y, w, h = cv2.boundingRect(contour)
                        aspect_ratio = w / h
                        
                        if 0.3 < aspect_ratio < 3.0:  # Reasonable aspect ratio
                            objects.append("rectangular_object")
                            # Draw bounding box
                            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 0, 255), 2)
            
            return list(set(objects))  # Remove duplicates
            
        except Exception as e:
            logger.error(f"Object detection error: {e}")
            return []

    def _stabilize_faces(self, current_faces: List) -> List:
        """
        Stabilize face detection by using history of detections
        """
        self.face_history.append(current_faces)
        
        if len(self.face_history) < 3:
            return current_faces
        
        # If we have consistent detections, use them
        if len(current_faces) > 0:
            return current_faces
        
        # If current detection failed, check recent history
        recent_detections = list(self.face_history)[-3:]
        face_counts = [len(faces) for faces in recent_detections]
        
        # If majority had faces, return last good detection
        if sum(1 for count in face_counts if count > 0) >= 2:
            for faces in reversed(recent_detections):
                if len(faces) > 0:
                    return faces
        
        return current_faces

    def _draw_face_corners(self, frame: np.ndarray, x: int, y: int, w: int, h: int):
        """
        Draw modern corner-style face detection rectangle
        """
        corner_length = 20
        thickness = 2
        color = (0, 255, 255)  # Yellow
        
        # Top-left corner
        cv2.line(frame, (x, y), (x + corner_length, y), color, thickness)
        cv2.line(frame, (x, y), (x, y + corner_length), color, thickness)
        
        # Top-right corner
        cv2.line(frame, (x + w, y), (x + w - corner_length, y), color, thickness)
        cv2.line(frame, (x + w, y), (x + w, y + corner_length), color, thickness)
        
        # Bottom-left corner
        cv2.line(frame, (x, y + h), (x + corner_length, y + h), color, thickness)
        cv2.line(frame, (x, y + h), (x, y + h - corner_length), color, thickness)
        
        # Bottom-right corner
        cv2.line(frame, (x + w, y + h), (x + w - corner_length, y + h), color, thickness)
        cv2.line(frame, (x + w, y + h), (x + w, y + h - corner_length), color, thickness)

    def get_performance_stats(self) -> Dict:
        """
        Get performance statistics
        """
        if not self.detection_times:
            return {"fps": 0, "avg_detection_time": 0, "frame_count": self.frame_count}
        
        avg_detection_time = sum(self.detection_times) / len(self.detection_times)
        fps = 1.0 / avg_detection_time if avg_detection_time > 0 else 0
        
        return {
            "fps": round(fps, 2),
            "avg_detection_time": round(avg_detection_time * 1000, 2),  # in ms
            "frame_count": self.frame_count,
            "blink_count": self.blink_counter
        }

# Global detector instance
lightweight_detector = LightweightDetector()

# Legacy function compatibility
def detectFace(frame):
    """Legacy compatibility function"""
    count, faces = lightweight_detector.detect_faces(frame)
    # Convert to old format if needed
    face_objects = []
    for (x, y, w, h) in faces:
        # Create a simple object to mimic dlib rectangle
        class FaceRect:
            def __init__(self, x, y, w, h):
                self._x, self._y, self._w, self._h = x, y, w, h
            def left(self): return self._x
            def top(self): return self._y
            def width(self): return self._w
            def height(self): return self._h
        
        face_objects.append(FaceRect(x, y, w, h))
    
    return count, face_objects

def isBlinking(faces, frame):
    """Legacy compatibility function"""
    # Convert faces format if needed
    face_rects = []
    for face in faces:
        if hasattr(face, 'left'):  # dlib format
            x, y, w, h = face.left(), face.top(), face.width(), face.height()
        else:  # tuple format
            x, y, w, h = face
        face_rects.append((x, y, w, h))
    
    status, count = lightweight_detector.detect_blinks(frame, face_rects)
    return (0, 0, status)  # Match old return format

def gazeDetection(faces, frame):
    """Legacy compatibility function"""
    face_rects = []
    for face in faces:
        if hasattr(face, 'left'):  # dlib format
            x, y, w, h = face.left(), face.top(), face.width(), face.height()
        else:  # tuple format
            x, y, w, h = face
        face_rects.append((x, y, w, h))
    
    return lightweight_detector.detect_head_pose(frame, face_rects)

def detectObject(frame):
    """Legacy compatibility function"""
    objects = lightweight_detector.detect_objects(frame)
    # Return in old format
    return [(obj, 0.8) for obj in objects]  # Add dummy confidence

def mouthTrack(faces, frame):
    """Legacy compatibility function - simplified"""
    if not faces:
        return "No face detected"
    
    # Simple mouth detection using lower face region
    try:
        for face in faces:
            if hasattr(face, 'left'):  # dlib format
                x, y, w, h = face.left(), face.top(), face.width(), face.height()
            else:  # tuple format
                x, y, w, h = face
            
            # Lower half of face for mouth region
            mouth_y = y + int(h * 0.6)
            mouth_roi = frame[mouth_y:y+h, x:x+w]
            
            # Simple color analysis for mouth movement
            if mouth_roi.size > 0:
                # Analyze red channel (lips are typically redder)
                red_channel = mouth_roi[:, :, 2]
                red_mean = np.mean(red_channel)
                
                if red_mean > 120:  # Threshold for open mouth
                    return "Mouth open"
                else:
                    return "Mouth closed"
        
        return "Mouth tracking"
        
    except Exception as e:
        logger.error(f"Mouth tracking error: {e}")
        return "Mouth tracking error"

def head_pose_detection(faces, frame):
    """Legacy compatibility function"""
    face_rects = []
    for face in faces:
        if hasattr(face, 'left'):  # dlib format
            x, y, w, h = face.left(), face.top(), face.width(), face.height()
        else:  # tuple format
            x, y, w, h = face
        face_rects.append((x, y, w, h))
    
    return lightweight_detector.detect_head_pose(frame, face_rects)
