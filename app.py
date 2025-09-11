#!/usr/bin/env python3
"""
AI-Based Online Exam Proctoring System
No JavaScript - Pure Python/Flask Implementation
Optimized for Speed and Accuracy
"""

import os
import sys
import logging
from pathlib import Path

# Setup basic logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_dependencies():
    """Check if required dependencies are available"""
    missing = []
    
    try:
        import cv2
    except ImportError:
        missing.append("opencv-python")
    
    try:
        import flask
    except ImportError:
        missing.append("flask")
    
    try:
        import numpy
    except ImportError:
        missing.append("numpy")
    
    if missing:
        logger.error("Missing dependencies: " + ", ".join(missing))
        logger.error("Install with: pip install " + " ".join(missing))
        return False
    
    return True

def setup_environment():
    """Setup environment if needed"""
    env_file = Path('.env')
    if not env_file.exists():
        logger.info("Creating .env file...")
        env_content = """# Flask Configuration
FLASK_SECRET_KEY=ai-proctoring-system-secret
FLASK_DEBUG=True
FLASK_HOST=127.0.0.1
FLASK_PORT=5000

# Camera Configuration
CAMERA_INDEX=0
VIDEO_WIDTH=640
VIDEO_HEIGHT=480
FPS=20

# Database Configuration (Optional)
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=root
DB_NAME=quizo
"""
        try:
            with open(env_file, 'w') as f:
                f.write(env_content)
            logger.info("Environment file created")
        except Exception as e:
            logger.warning(f"Could not create .env file: {e}")

def main():
    """Main application entry point"""
    logger.info("🚀 Starting AI-Based Online Exam Proctoring System")
    logger.info("📝 Pure Python/Flask - No JavaScript")
    logger.info("=" * 60)
    
    # Check dependencies
    if not check_dependencies():
        logger.error("❌ Dependency check failed")
        return False
    
    # Setup environment
    setup_environment()
    
    # Try to start the enhanced server
    try:
        logger.info("🌐 Starting Enhanced Server...")
        from enhanced_server import app
        
        # Get configuration
        host = os.getenv('FLASK_HOST', '127.0.0.1')
        port = int(os.getenv('FLASK_PORT', 5000))
        debug = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
        
        logger.info(f"✅ Server Configuration:")
        logger.info(f"   📍 URL: http://{host}:{port}")
        logger.info(f"   🔧 Debug: {debug}")
        logger.info(f"   🎯 Features: Fast AI Proctoring, No JS, Pure Flask")
        logger.info("")
        logger.info("🎉 Ready! Open your browser and navigate to the URL above")
        logger.info("=" * 60)
        
        # Run the application
        app.run(
            host=host,
            port=port,
            debug=debug,
            threaded=True,
            use_reloader=False
        )
        
    except ImportError as e:
        logger.error(f"❌ Cannot import enhanced server: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ Server error: {e}")
        return False
    
    return True

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logger.info("\n👋 Server stopped by user")
    except Exception as e:
        logger.error(f"💥 Unexpected error: {e}")
        sys.exit(1)
