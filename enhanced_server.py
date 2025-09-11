import os
import sys
import time
import logging
from datetime import datetime, timedelta
from typing import Optional

from flask import Flask, render_template, Response, request, jsonify, redirect, url_for, session, flash
from flask_cors import CORS
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import modules - Use simple database helper to avoid MySQL dependency
try:
    from backend.simple_db_helper import db_manager, insert_signup, search_login_credentials
    print("✅ Using simple database (no MySQL required)")
except ImportError:
    try:
        from backend.enhanced_db_helper import db_manager, insert_signup, search_login_credentials
        print("✅ Using enhanced database (MySQL)")
    except ImportError:
        try:
            from backend.db_helper import insert_signup, search_login_credentials
            db_manager = None
            print("✅ Using basic database (MySQL)")
        except ImportError:
            print("❌ No database helper available")
            db_manager = None

from questions import get_all_questions, get_question_by_index, get_total_questions

# Try to import fast proctoring, fall back to optimized, then original
try:
    from fast_proctoring import start_fast_proctoring, stop_fast_proctoring, get_fast_proctoring_status
    FAST_PROCTORING = True
    OPTIMIZED_PROCTORING = False
except ImportError:
    try:
        from optimized_proctoring import start_optimized_proctoring, stop_optimized_proctoring
        FAST_PROCTORING = False
        OPTIMIZED_PROCTORING = True
    except ImportError:
        try:
            from main import proctoringAlgo
            FAST_PROCTORING = False
            OPTIMIZED_PROCTORING = False
        except ImportError:
            proctoringAlgo = None
            FAST_PROCTORING = False
            OPTIMIZED_PROCTORING = False

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('exam_proctoring.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Configuration
app.config.update(
    SECRET_KEY=os.getenv('FLASK_SECRET_KEY', 'dev-secret-change-me-in-production'),
    PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    WTF_CSRF_ENABLED=True
)

# Global variables
active_sessions = {}
running = True

# Initialize database tables if using enhanced db
if db_manager:
    try:
        db_manager.create_tables()
        logger.info("Database tables initialized")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")

# Helper functions
def validate_email(email: str) -> bool:
    """Basic email validation"""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def validate_password(password: str) -> tuple[bool, str]:
    """Password validation with requirements"""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    if not any(c.isupper() for c in password):
        return False, "Password must contain at least one uppercase letter"
    if not any(c.islower() for c in password):
        return False, "Password must contain at least one lowercase letter"
    if not any(c.isdigit() for c in password):
        return False, "Password must contain at least one number"
    return True, "Password is valid"

# Test route for debugging
@app.route('/test')
def test_page():
    """Simple test page"""
    return f"""
    <html>
        <head><title>Test Page</title></head>
        <body>
            <h1>✅ Flask Server Working!</h1>
            <p>Database: {type(db_manager).__name__}</p>
            <p>Time: {datetime.now()}</p>
            <a href="/">← Back to Login</a>
        </body>
    </html>
    """

# Main routes
@app.route('/simple')
def simple_login():
    """Simple login page for testing"""
    mode = request.args.get('mode', 'signin')
    return render_template('simple_login.html', mode=mode)

@app.route('/')
def index_page():
    """Main landing page with mode support"""
    # Redirect to simple login for now to fix the display issue
    return redirect(url_for('simple_login'))
    # mode = request.args.get('mode', 'signin')
    # return render_template('index.html', mode=mode)

@app.route('/dismiss_flash', methods=['POST'])
def dismiss_flash():
    """Dismiss flash messages (server-side)"""
    # Flash messages are automatically cleared after being displayed once
    return redirect(request.referrer or url_for('index_page'))

@app.route('/dashboard')
def dashboard():
    """User dashboard with quiz history"""
    if 'user' not in session:
        flash('Please login to access dashboard', 'error')
        return redirect(url_for('index_page'))
    
    user_email = session['user']
    quiz_history = []
    
    # Simple database doesn't have quiz history yet, so we'll show empty history
    # This allows the dashboard to render properly
    try:
        logger.info(f"Loading dashboard for user: {user_email}")
        # For simple database, quiz_history remains empty list
        # In the future, we could add quiz history to simple_db_helper.py
    except Exception as e:
        logger.error(f"Error loading dashboard: {e}")
    
    return render_template('dashboard.html', 
                         user_email=user_email, 
                         quiz_history=quiz_history)

# Authentication routes
@app.route('/signup', methods=['POST'])
def signup_form():
    """Handle user registration"""
    try:
        email = request.form.get('email', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        
        # Validation
        if not all([email, username, password, confirm]):
            flash('Please fill out all required fields.', 'error')
            return redirect(url_for('index_page'))
        
        if not validate_email(email):
            flash('Please enter a valid email address.', 'error')
            return redirect(url_for('index_page'))
        
        if len(username) < 3:
            flash('Username must be at least 3 characters long.', 'error')
            return redirect(url_for('index_page'))
        
        valid_pwd, pwd_msg = validate_password(password)
        if not valid_pwd:
            flash(pwd_msg, 'error')
            return redirect(url_for('index_page'))
        
        if password != confirm:
            flash('Password fields do not match. Try again.', 'error')
            return redirect(url_for('index_page'))
        
        # Attempt to create user
        result = insert_signup(email, username, password)
        if result == 1:
            flash('Account created successfully. Please sign in.', 'success')
            logger.info(f"New user registered: {email}")
        else:
            flash('Error creating account. Email may already exist.', 'error')
        
    except Exception as e:
        logger.error(f"Signup error: {e}")
        flash('An error occurred during registration. Please try again.', 'error')
    
    return redirect(url_for('index_page'))

@app.route('/login', methods=['POST'])
def login_form():
    """Handle user login"""
    try:
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        
        if not email or not password:
            flash('Please fill out all required fields.', 'error')
            return redirect(url_for('index_page'))
        
        if not validate_email(email):
            flash('Please enter a valid email address.', 'error')
            return redirect(url_for('index_page'))
        
        # Authenticate user
        if hasattr(db_manager, 'authenticate_user'):
            # Try enhanced/simple database authentication
            user = db_manager.authenticate_user(email, password)
            if user:
                session['user'] = email
                session['user_id'] = user.get('id', 1)
                session['username'] = user.get('username', email.split('@')[0])
                session['role'] = user.get('role', 'student')
                session.permanent = True
                
                logger.info(f"User logged in: {email}")
                flash(f'Welcome back, {session["username"]}!', 'success')
                return redirect(url_for('dashboard'))
        
        # Fallback to legacy authentication
        if search_login_credentials(email, password):
            session['user'] = email
            session['username'] = email.split('@')[0]  # Extract username from email
            session.permanent = True
            logger.info(f"User logged in (legacy): {email}")
            return redirect(url_for('dashboard'))  # Changed from quix_page to dashboard
        
        flash("Invalid login credentials. Please try again.", 'error')
        
    except Exception as e:
        logger.error(f"Login error: {e}")
        flash('An error occurred during login. Please try again.', 'error')
    
    return redirect(url_for('index_page'))

@app.route('/logout')
def logout():
    """User logout"""
    user_email = session.get('user', 'Unknown')
    session.clear()
    logger.info(f"User logged out: {user_email}")
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('index_page'))

# Quiz routes
@app.route('/quiz_html')
def quix_page():
    """Main quiz interface"""
    if 'user' not in session:
        flash('Please login to start the quiz', 'error')
        return redirect(url_for('index_page'))
    
    try:
        # Initialize quiz session state if not present
        if 'quiz' not in session:
            total_questions = get_total_questions()
            quiz_session_id = None
            
            # Create database session if using enhanced db (not available in simple db)
            quiz_session_id = None
            if hasattr(db_manager, 'create_quiz_session') and 'user_id' in session:
                try:
                    quiz_session_id = db_manager.create_quiz_session(
                        session['user_id'], total_questions
                    )
                except AttributeError:
                    logger.info("Using simple database - no quiz session tracking")
            
            session['quiz'] = {
                'index': 0,
                'score': 0,
                'total': total_questions,
                'started_at': time.time(),
                'session_id': quiz_session_id,
                'question_start': time.time()
            }
            
            logger.info(f"Quiz started for user: {session['user']}")
        
        current_question = get_question_by_index(session['quiz']['index'])
        if not current_question:
            return redirect(url_for('quiz_result'))
        
        return render_template('quiz.html', 
                             question=current_question, 
                             quiz=session['quiz'])
    
    except Exception as e:
        logger.error(f"Quiz page error: {e}")
        flash('Error loading quiz. Please try again.', 'error')
        return redirect(url_for('dashboard') if db_manager else url_for('index_page'))

@app.route('/quiz/answer', methods=['POST'])
def quiz_answer():
    """Handle quiz answer submission"""
    if 'user' not in session or 'quiz' not in session:
        return redirect(url_for('index_page'))
    
    try:
        choice = request.form.get('choice')
        if not choice:
            flash('Please select an answer.', 'error')
            return redirect(url_for('quix_page'))
        
        quiz_state = session['quiz']
        current_idx = quiz_state['index']
        question = get_question_by_index(current_idx)
        
        if question:
            is_correct = choice == question['answer']
            time_spent = int(time.time() - quiz_state.get('question_start', time.time()))
            
            if is_correct:
                session['quiz']['score'] += 1
            
            # Record answer in database (if enhanced database is available)
            if hasattr(db_manager, 'record_answer') and quiz_state.get('session_id'):
                try:
                    db_manager.record_answer(
                        quiz_state['session_id'],
                        current_idx + 1,
                        choice,
                        is_correct,
                        time_spent
                    )
                except AttributeError:
                    logger.info("Using simple database - no answer recording")
            
            logger.info(f"Answer recorded: Q{current_idx + 1}, Correct: {is_correct}")
        
        # Move to next question
        session['quiz']['index'] += 1
        session['quiz']['question_start'] = time.time()
        
        if session['quiz']['index'] >= session['quiz']['total']:
            return redirect(url_for('quiz_result'))
        
        return redirect(url_for('quix_page'))
    
    except Exception as e:
        logger.error(f"Answer submission error: {e}")
        flash('Error processing answer. Please try again.', 'error')
        return redirect(url_for('quix_page'))

@app.route('/quiz/timeout')
def quiz_timeout():
    """Handle quiz question timeout"""
    if 'user' not in session or 'quiz' not in session:
        return redirect(url_for('index_page'))
    
    # Auto-advance to next question on timeout
    session['quiz']['index'] += 1
    if session['quiz']['index'] >= session['quiz']['total']:
        return redirect(url_for('quiz_result'))
    
    flash('Time expired for previous question', 'warning')
    return redirect(url_for('quix_page'))

@app.route('/quiz/result')
def quiz_result():
    """Display quiz results"""
    if 'user' not in session or 'quiz' not in session:
        return redirect(url_for('index_page'))
    
    try:
        quiz_state = session['quiz']
        score = quiz_state['score']
        total = quiz_state['total']
        time_taken = int(time.time() - quiz_state['started_at'])
        
        # Complete session in database
        if db_manager and quiz_state.get('session_id'):
            db_manager.complete_quiz_session(
                quiz_state['session_id'],
                score,
                time_taken
            )
        
        # Calculate percentage and grade
        percentage = (score / total) * 100 if total > 0 else 0
        grade = 'A' if percentage >= 90 else 'B' if percentage >= 80 else 'C' if percentage >= 70 else 'D' if percentage >= 60 else 'F'
        
        logger.info(f"Quiz completed: {session['user']}, Score: {score}/{total} ({percentage:.1f}%)")
        
        # Clean up quiz session
        session.pop('quiz', None)
        
        return render_template('quiz_result.html', 
                             score=score, 
                             total=total,
                             percentage=percentage,
                             grade=grade,
                             time_taken=time_taken)
    
    except Exception as e:
        logger.error(f"Quiz result error: {e}")
        flash('Error displaying results.', 'error')
        return redirect(url_for('dashboard') if db_manager else url_for('index_page'))

# Video streaming routes
@app.route('/video_feed')
def video_feed():
    """Stream video feed with proctoring"""
    if 'user' not in session:
        logger.warning("Unauthorized video feed access attempt")
        return Response(status=401)
    
    try:
        session_id = session.get('quiz', {}).get('session_id')
        
        if FAST_PROCTORING:
            logger.info("Using fast proctoring system")
            return Response(start_fast_proctoring(session_id),
                          mimetype='multipart/x-mixed-replace; boundary=frame')
        elif OPTIMIZED_PROCTORING:
            logger.info("Using optimized proctoring system")
            return Response(start_optimized_proctoring(session_id),
                          mimetype='multipart/x-mixed-replace; boundary=frame')
        elif proctoringAlgo:
            logger.info("Using legacy proctoring system")
            return Response(proctoringAlgo(), 
                          mimetype='multipart/x-mixed-replace; boundary=frame')
        else:
            logger.warning("No proctoring system available, using fallback")
            # Fallback: return empty video stream
            def empty_stream():
                while True:
                    yield b'--frame\r\nContent-Type: image/jpeg\r\n\r\n\r\n'
                    time.sleep(0.1)
            return Response(empty_stream(),
                          mimetype='multipart/x-mixed-replace; boundary=frame')
    except Exception as e:
        logger.error(f"Video feed error: {e}")
        return Response(status=500)

# API routes (backward compatibility)
@app.route('/signup_data', methods=['POST'])
def signup_data_api():
    """Legacy API endpoint for signup"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'Invalid payload'}), 400
        
        result = insert_signup(
            data.get('signupEmail'),
            data.get('username'),
            data.get('signupPassword')
        )
        
        if result == 1:
            return jsonify({'message': 'Data inserted successfully!'})
        else:
            return jsonify({'message': 'Error inserting data'}), 400
    
    except Exception as e:
        logger.error(f"API signup error: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/login_data', methods=['POST'])
def login_data_api():
    """Legacy API endpoint for login"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'Invalid payload'}), 400
        
        result = search_login_credentials(
            data.get('email'),
            data.get('password')
        )
        
        if result:
            return jsonify({'success': True})
        else:
            return jsonify({'message': 'Invalid credentials'}), 401
    
    except Exception as e:
        logger.error(f"API login error: {e}")
        return jsonify({'message': 'Internal server error'}), 500

# Admin routes
@app.route('/admin')
def admin_panel():
    """Admin dashboard"""
    if 'user' not in session or session.get('role') != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('index_page'))
    
    # Basic admin stats
    stats = {
        'total_users': 0,
        'total_sessions': 0,
        'active_sessions': len(active_sessions)
    }
    
    if db_manager:
        try:
            connection = db_manager.get_connection()
            cursor = connection.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM users")
            stats['total_users'] = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM quiz_sessions")
            stats['total_sessions'] = cursor.fetchone()[0]
            
            cursor.close()
            connection.close()
        except Exception as e:
            logger.error(f"Error fetching admin stats: {e}")
    
    return render_template('admin.html', stats=stats)

# Error handlers
@app.errorhandler(404)
def not_found(error):
    logger.warning(f"404 error: {request.url}")
    return render_template('error.html', error_code=404, error_message="Page not found"), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"500 error: {error}")
    return render_template('error.html', error_code=500, error_message="Internal server error"), 500

# Health check endpoint
@app.route('/health')
def health_check():
    """Health check endpoint"""
    proctoring_status = 'none'
    if FAST_PROCTORING:
        proctoring_status = 'fast'
    elif OPTIMIZED_PROCTORING:
        proctoring_status = 'optimized'
    elif 'proctoringAlgo' in globals():
        proctoring_status = 'legacy'
    
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '2.1.0',
        'proctoring_system': proctoring_status,
        'fast_proctoring': FAST_PROCTORING,
        'optimized_proctoring': OPTIMIZED_PROCTORING,
        'enhanced_db': db_manager is not None
    })

# Cleanup function
@app.route('/stop_camera')
def stop_camera():
    """Stop camera and cleanup"""
    global running
    running = False
    
    try:
        if FAST_PROCTORING:
            stop_fast_proctoring()
        elif OPTIMIZED_PROCTORING:
            stop_optimized_proctoring()
    except Exception as e:
        logger.warning(f"Error stopping proctoring: {e}")
    
    logger.info('Camera and server stopping...')
    # Don't force exit in production
    if app.config.get('ENV') == 'development':
        os._exit(0)
    
    return jsonify({'message': 'System shutting down'})

# Application startup
if __name__ == "__main__":
    logger.info("Starting Enhanced Exam Proctoring Server...")
    
    # Configuration
    debug_mode = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    port = int(os.getenv('FLASK_PORT', 5000))
    host = os.getenv('FLASK_HOST', '127.0.0.1')
    
    logger.info(f"Server starting on {host}:{port}, Debug: {debug_mode}")
    logger.info(f"Fast Proctoring: {FAST_PROCTORING}")
    logger.info(f"Optimized Proctoring: {OPTIMIZED_PROCTORING}")
    logger.info(f"Enhanced Database: {db_manager is not None}")
    
    app.run(
        host=host,
        port=port,
        debug=debug_mode,
        threaded=True
    )
