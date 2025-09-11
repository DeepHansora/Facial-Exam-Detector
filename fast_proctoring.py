import cv2
import time
import threading
import queue
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import os
from collections import deque
import numpy as np

# Import our lightweight detection
from lightweight_detection import LightweightDetector

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FastProctoring:
    def __init__(self, session_id: Optional[int] = None):
        self.session_id = session_id
        self.running = False
        
        # Configuration for maximum performance
        self.camera_index = int(os.getenv('CAMERA_INDEX', 0))
        self.video_width = int(os.getenv('VIDEO_WIDTH', 320))  # Reduced resolution for speed
        self.video_height = int(os.getenv('VIDEO_HEIGHT', 240))
        self.fps = int(os.getenv('FPS', 20))  # Moderate FPS
        
        # Ultra-light processing
        self.skip_frames = 3  # Process every 4th frame
        self.frame_counter = 0
        
        # Detection state
        self.detector = LightweightDetector()
        self.violation_history = deque(maxlen=50)  # Keep last 50 violations
        
        # Threading for better performance
        self.frame_queue = queue.Queue(maxsize=5)
        self.result_queue = queue.Queue(maxsize=10)
        
        # Camera
        self.camera = None
        self._init_camera()
        
        # Performance tracking
        self.performance_stats = {
            'total_frames': 0,
            'processed_frames': 0,
            'violations': 0,
            'start_time': time.time()
        }
        
    def _init_camera(self):
        """Initialize camera with optimized settings for speed"""
        try:
            self.camera = cv2.VideoCapture(self.camera_index)
            if not self.camera.isOpened():
                # Try different camera indices
                for i in range(3):
                    self.camera = cv2.VideoCapture(i)
                    if self.camera.isOpened():
                        logger.info(f"Camera found at index {i}")
                        break
                else:
                    raise Exception("No camera found")
                
            # Set camera properties for maximum performance
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, self.video_width)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, self.video_height)
            self.camera.set(cv2.CAP_PROP_FPS, self.fps)
            self.camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimize latency
            
            # Additional optimizations
            self.camera.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M', 'J', 'P', 'G'))
            
            logger.info(f"Camera initialized: {self.video_width}x{self.video_height} @ {self.fps}fps")
            
        except Exception as e:
            logger.error(f"Camera initialization failed: {e}")
            raise

    def _process_frame_fast(self, frame: np.ndarray) -> Dict:
        """Ultra-fast frame processing with minimal CPU usage"""
        detections = {
            'timestamp': datetime.now().isoformat(),
            'face_count': 0,
            'face_status': 'No detection',
            'violations': [],
            'performance': {}
        }
        
        start_time = time.time()
        
        try:
            # Primary face detection
            face_count, faces = self.detector.detect_faces(frame)
            detections['face_count'] = face_count
            
            # Violation detection
            if face_count > 1:
                detections['face_status'] = f'Multiple faces: {face_count}'
                detections['violations'].append({
                    'type': 'multiple_faces',
                    'confidence': 1.0,
                    'details': {'count': face_count}
                })
            elif face_count == 0:
                detections['face_status'] = 'No face detected'
                detections['violations'].append({
                    'type': 'no_face',
                    'confidence': 1.0,
                    'details': {}
                })
            else:
                detections['face_status'] = 'Face detected'
                
                # Only run additional detections if processing load is low
                if self.frame_counter % 6 == 0:  # Every 6th processed frame
                    try:
                        # Blink detection
                        blink_status, blink_count = self.detector.detect_blinks(frame, faces)
                        detections['blink_status'] = blink_status
                        detections['blink_count'] = blink_count
                        
                        # Head pose (very lightweight)
                        head_pose = self.detector.detect_head_pose(frame, faces)
                        detections['head_pose'] = head_pose
                        
                        if head_pose in ['Looking left', 'Looking right', 'Looking up', 'Looking down']:
                            detections['violations'].append({
                                'type': 'suspicious_head_pose',
                                'confidence': 0.7,
                                'details': {'pose': head_pose}
                            })
                    
                    except Exception as e:
                        logger.warning(f"Additional detection error: {e}")
            
            # Object detection only occasionally for performance
            if self.frame_counter % 10 == 0:  # Every 10th processed frame
                try:
                    objects = self.detector.detect_objects(frame)
                    if objects:
                        detections['objects'] = objects
                        detections['violations'].append({
                            'type': 'suspicious_objects',
                            'confidence': 0.6,
                            'details': {'objects': objects}
                        })
                except Exception as e:
                    logger.warning(f"Object detection error: {e}")
            
            # Performance stats
            processing_time = time.time() - start_time
            detections['performance'] = {
                'processing_time_ms': round(processing_time * 1000, 2),
                'fps': round(1.0 / processing_time, 1) if processing_time > 0 else 0
            }
            
        except Exception as e:
            logger.error(f"Frame processing error: {e}")
            detections['error'] = str(e)
        
        return detections

    def start_proctoring(self):
        """Start ultra-fast proctoring system"""
        if not self.camera or not self.camera.isOpened():
            raise Exception("Camera not initialized")
            
        self.running = True
        self.performance_stats['start_time'] = time.time()
        logger.info("Starting fast proctoring system...")
        
        # Start background processing thread
        processing_thread = threading.Thread(target=self._processing_worker, daemon=True)
        processing_thread.start()
        
        try:
            frame_skip_counter = 0
            
            while self.running:
                ret, frame = self.camera.read()
                if not ret:
                    logger.error("Failed to read frame")
                    break
                
                self.performance_stats['total_frames'] += 1
                
                # Skip frames for performance
                frame_skip_counter += 1
                if frame_skip_counter % (self.skip_frames + 1) != 0:
                    # Still encode skipped frames for display
                    _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 70])
                    frame_bytes = buffer.tobytes()
                    
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                    continue
                
                # Add frame to processing queue (non-blocking)
                if not self.frame_queue.full():
                    self.frame_queue.put((frame.copy(), time.time()))
                
                # Add performance overlay
                self._add_performance_overlay(frame)
                
                # Encode frame for streaming with optimized quality
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
                frame_bytes = buffer.tobytes()
                
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                
                # Control frame rate precisely
                time.sleep(1.0 / self.fps)
                
        except Exception as e:
            logger.error(f"Proctoring error: {e}")
        finally:
            self.stop_proctoring()

    def _processing_worker(self):
        """Background worker for processing frames with minimal CPU usage"""
        while self.running:
            try:
                if not self.frame_queue.empty():
                    frame, timestamp = self.frame_queue.get(timeout=0.5)
                    
                    # Process frame
                    self.frame_counter += 1
                    self.performance_stats['processed_frames'] += 1
                    
                    detections = self._process_frame_fast(frame)
                    
                    # Store violations
                    if detections.get('violations'):
                        self.violation_history.extend(detections['violations'])
                        self.performance_stats['violations'] += len(detections['violations'])
                        
                        # Log only severe violations to reduce overhead
                        for violation in detections['violations']:
                            if violation['type'] in ['multiple_faces', 'no_face']:
                                logger.warning(f"Violation: {violation['type']}")
                    
                    # Store result (non-blocking)
                    if not self.result_queue.full():
                        self.result_queue.put(detections)
                
                else:
                    time.sleep(0.01)  # Small sleep to prevent CPU spinning
                    
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Processing worker error: {e}")

    def _add_performance_overlay(self, frame):
        """Add minimal performance information to frame"""
        try:
            # Get performance stats
            stats = self.detector.get_performance_stats()
            runtime = time.time() - self.performance_stats['start_time']
            
            # Create overlay text
            overlay_text = [
                f"FPS: {stats.get('fps', 0):.1f}",
                f"Faces: {self.performance_stats.get('last_face_count', 0)}",
                f"Violations: {len(self.violation_history)}"
            ]
            
            # Draw overlay
            y_offset = 20
            for text in overlay_text:
                cv2.putText(frame, text, (10, y_offset), cv2.FONT_HERSHEY_SIMPLEX, 
                           0.5, (0, 255, 0), 1)
                y_offset += 20
                
        except Exception as e:
            logger.debug(f"Overlay error: {e}")

    def stop_proctoring(self):
        """Stop proctoring and cleanup"""
        self.running = False
        
        if self.camera:
            self.camera.release()
        
        # Generate final report
        report = self._generate_session_report()
        logger.info(f"Proctoring stopped. Final report: {report}")

    def _generate_session_report(self) -> Dict:
        """Generate performance and violation summary"""
        runtime = time.time() - self.performance_stats['start_time']
        
        violation_summary = {}
        for violation in self.violation_history:
            v_type = violation['type']
            violation_summary[v_type] = violation_summary.get(v_type, 0) + 1
        
        detector_stats = self.detector.get_performance_stats()
        
        report = {
            'session_id': self.session_id,
            'runtime_seconds': round(runtime, 2),
            'total_frames': self.performance_stats['total_frames'],
            'processed_frames': self.performance_stats['processed_frames'],
            'processing_efficiency': round(
                self.performance_stats['processed_frames'] / max(self.performance_stats['total_frames'], 1) * 100, 2
            ),
            'average_fps': round(detector_stats.get('fps', 0), 2),
            'total_violations': len(self.violation_history),
            'violation_breakdown': violation_summary,
            'blink_count': detector_stats.get('blink_count', 0)
        }
        
        return report

    def get_current_status(self) -> Dict:
        """Get current system status"""
        try:
            latest_result = self.result_queue.get_nowait()
            latest_result['system_status'] = 'running' if self.running else 'stopped'
            latest_result['performance_stats'] = self.performance_stats
            return latest_result
        except queue.Empty:
            return {
                'status': 'running' if self.running else 'no_data',
                'system_status': 'running' if self.running else 'stopped',
                'performance_stats': self.performance_stats
            }

# Global proctoring instance
fast_proctoring_system = None

def start_fast_proctoring(session_id: Optional[int] = None):
    """Start fast proctoring system"""
    global fast_proctoring_system
    try:
        fast_proctoring_system = FastProctoring(session_id)
        return fast_proctoring_system.start_proctoring()
    except Exception as e:
        logger.error(f"Failed to start fast proctoring: {e}")
        # Return empty stream as fallback
        def empty_stream():
            while True:
                yield b'--frame\r\nContent-Type: image/jpeg\r\n\r\n\r\n'
                time.sleep(0.1)
        return empty_stream()

def stop_fast_proctoring():
    """Stop fast proctoring system"""
    global fast_proctoring_system
    if fast_proctoring_system:
        fast_proctoring_system.stop_proctoring()
        fast_proctoring_system = None

def get_fast_proctoring_status():
    """Get current proctoring status"""
    global fast_proctoring_system
    if fast_proctoring_system:
        return fast_proctoring_system.get_current_status()
    return {'status': 'Not running'}

# Legacy compatibility
def proctoringAlgo():
    """Legacy function for compatibility with old server"""
    return start_fast_proctoring()
