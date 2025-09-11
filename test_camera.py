#!/usr/bin/env python3
"""
Camera and Detection Test Script
Tests the lightweight detection system
"""

import cv2
import time
import logging
import sys
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_opencv():
    """Test OpenCV installation"""
    try:
        import cv2
        logger.info(f"✓ OpenCV version: {cv2.__version__}")
        return True
    except ImportError:
        logger.error("✗ OpenCV not installed")
        return False

def test_camera():
    """Test camera access"""
    try:
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            # Try other camera indices
            for i in range(1, 4):
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    logger.info(f"✓ Camera found at index {i}")
                    break
            else:
                logger.error("✗ No camera found")
                return False
        
        # Test frame capture
        ret, frame = cap.read()
        if not ret:
            logger.error("✗ Cannot read from camera")
            cap.release()
            return False
        
        height, width = frame.shape[:2]
        logger.info(f"✓ Camera resolution: {width}x{height}")
        cap.release()
        return True
        
    except Exception as e:
        logger.error(f"✗ Camera test failed: {e}")
        return False

def test_face_detection():
    """Test face detection with built-in cascades"""
    try:
        # Test cascade loading
        face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
        eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
        
        if face_cascade.empty():
            logger.error("✗ Face cascade not loaded")
            return False
        
        if eye_cascade.empty():
            logger.error("✗ Eye cascade not loaded")
            return False
        
        logger.info("✓ Haar cascades loaded successfully")
        return True
        
    except Exception as e:
        logger.error(f"✗ Face detection test failed: {e}")
        return False

def test_lightweight_detection():
    """Test our lightweight detection system"""
    try:
        # Add current directory to path
        sys.path.insert(0, str(Path.cwd()))
        
        from lightweight_detection import LightweightDetector
        
        detector = LightweightDetector()
        logger.info("✓ Lightweight detector initialized")
        
        # Test with camera
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            logger.warning("⚠ Camera not available for detection test")
            cap.release()
            return True
        
        # Capture a few frames
        for i in range(5):
            ret, frame = cap.read()
            if ret:
                count, faces = detector.detect_faces(frame)
                logger.info(f"Frame {i+1}: {count} faces detected")
        
        cap.release()
        stats = detector.get_performance_stats()
        logger.info(f"✓ Performance: {stats['fps']} FPS, {stats['frame_count']} frames processed")
        
        return True
        
    except ImportError as e:
        logger.error(f"✗ Cannot import lightweight detection: {e}")
        return False
    except Exception as e:
        logger.error(f"✗ Lightweight detection test failed: {e}")
        return False

def test_live_demo():
    """Run live detection demo"""
    try:
        # Add current directory to path
        sys.path.insert(0, str(Path.cwd()))
        
        from lightweight_detection import LightweightDetector
        
        detector = LightweightDetector()
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            logger.error("✗ Camera not available for live demo")
            return False
        
        logger.info("✓ Starting live demo - press 'q' to quit, 's' to skip")
        
        frame_count = 0
        start_time = time.time()
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process frame
            face_count, faces = detector.detect_faces(frame)
            
            # Add text overlay
            cv2.putText(frame, f"Faces: {face_count}", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # Calculate FPS
            frame_count += 1
            if frame_count % 30 == 0:
                elapsed = time.time() - start_time
                fps = frame_count / elapsed
                logger.info(f"Live FPS: {fps:.1f}")
            
            # Show frame
            cv2.imshow('Fast Proctoring Demo', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                logger.info("Demo stopped by user")
                break
            elif key == ord('s'):
                logger.info("Skipping live demo")
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        # Final stats
        elapsed = time.time() - start_time
        if elapsed > 0:
            final_fps = frame_count / elapsed
            logger.info(f"✓ Demo completed: {final_fps:.1f} average FPS")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Live demo failed: {e}")
        return False

def main():
    """Run all tests"""
    logger.info("🧪 Testing Fast AI Proctoring System")
    logger.info("=" * 40)
    
    tests = [
        ("OpenCV Installation", test_opencv),
        ("Camera Access", test_camera),
        ("Face Detection Cascades", test_face_detection),
        ("Lightweight Detection", test_lightweight_detection),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"\n🔬 Testing {test_name}...")
        try:
            if test_func():
                passed += 1
                logger.info(f"✅ {test_name}: PASSED")
            else:
                logger.error(f"❌ {test_name}: FAILED")
        except Exception as e:
            logger.error(f"❌ {test_name}: ERROR - {e}")
    
    logger.info(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 All tests passed! System is ready.")
        
        # Ask for live demo
        try:
            response = input("\nRun live camera demo? (y/N): ").lower()
            if response.startswith('y'):
                test_live_demo()
        except KeyboardInterrupt:
            logger.info("Skipping live demo")
    else:
        logger.error("⚠️  Some tests failed. Please check the issues above.")
    
    logger.info("\n🏁 Testing complete!")

if __name__ == '__main__':
    main()
