from flask import Flask, render_template, Response, request, jsonify, redirect, url_for, session, flash
from flask_cors import CORS
from backend.db_helper import *
from main import *
from questions import get_all_questions, get_question_by_index, get_total_questions
import os
import sys
import time

app = Flask(__name__)
CORS(app)
# Secret key for sessions
app.config['SECRET_KEY'] = os.environ.get('FLASK_SECRET_KEY', 'dev-secret-change-me')

"""
Code for the database backend server. 
"""
# Receiving the sign_up data credientals (JSON API, keeping for compatibility)
@app.route('/signup_data', methods=['POST'])
def signup_data():
    data = request.get_json()
    if not data:
        return jsonify({'message': 'Invalid payload'}), 400
    if((insert_signup(data.get('signupEmail'), data.get('username'), data.get('signupPassword'))) == 1):
        response_data = {'message': 'Data inserted successfully!'}
    else:
        response_data = {'message': 'Error in inserting the Data!'}
    return jsonify(response_data)

# New: HTML form-based signup (Python replacement for login_script.js signup)
@app.route('/signup', methods=['POST'])
def signup_form():
    signupEmail = request.form.get('email')
    username = request.form.get('username')
    signupPassword = request.form.get('password')
    confirm = request.form.get('confirm_password')
    if not signupEmail or not username or not signupPassword or not confirm:
        flash('Please fill out all required fields.', 'error')
        return redirect(url_for('index_page'))
    if signupPassword != confirm:
        flash('Password fields do not match. Try again.', 'error')
        return redirect(url_for('index_page'))
    if insert_signup(signupEmail, username, signupPassword) == 1:
        flash('Account created successfully. Please sign in.', 'success')
    else:
        flash('Error creating account. Email may already exist.', 'error')
    return redirect(url_for('index_page'))


# Receiving the login_data credentials (JSON API, keeping for compatibility)
@app.route('/login_data', methods=['POST'])
def login_data():
    data = request.get_json()
    if not data:
        return jsonify({'message': 'Invalid payload'}), 400
    response_data = search_login_credentials(data.get('email'), data.get('password'))
    if response_data:
        return jsonify(response_data)
    return jsonify({'message': 'Data not found!'}), 404

# New: HTML form-based login (Python replacement for login_script.js login)
@app.route('/login', methods=['POST'])
def login_form():
    email = request.form.get('email')
    password = request.form.get('password')
    if not email or not password:
        flash('Please fill out all required fields.', 'error')
        return redirect(url_for('index_page'))
    ok = search_login_credentials(email, password)
    if ok:
        session['user'] = email
        return redirect(url_for('quix_page'))
    flash("Login credentials don't match our database.", 'error')
    return redirect(url_for('index_page'))


#Router to render the index HTML template
@app.route('/')
def index_page():
    return render_template('index.html')


#Router to render the Main Quiz HTML template
@app.route('/quiz_html')
def quix_page():
    if 'user' not in session:
        return redirect(url_for('index_page'))
    # Initialize quiz session state if not present
    if 'quiz' not in session:
        session['quiz'] = {
            'index': 0,
            'score': 0,
            'total': get_total_questions(),
            'started_at': time.time()
        }
    q = get_question_by_index(session['quiz']['index'])
    return render_template('quiz.html', question=q, quiz=session['quiz'])


#Router to stream video frames
@app.route('/video_feed')
def video_feed():
    if 'user' not in session:
        return redirect(url_for('index_page'))
    return Response(proctoringAlgo(), mimetype='multipart/x-mixed-replace; boundary=frame')


#Router to stop the camera and flask server
@app.route('/stop_camera')
def stop_camera():
    global running
    running = False
    main_app()
    print('Camera and Server stopping.....')
    os._exit(0) 
    return 

# Quiz answer submission and navigation (Python replacement for script.js flow)
@app.route('/quiz/answer', methods=['POST'])
def quiz_answer():
    if 'user' not in session or 'quiz' not in session:
        return redirect(url_for('index_page'))
    choice = request.form.get('choice')
    idx = session['quiz']['index']
    q = get_question_by_index(idx)
    if q and choice is not None:
        # compare text equality
        if choice == q['answer']:
            session['quiz']['score'] += 1
    # advance to next question
    session['quiz']['index'] += 1
    if session['quiz']['index'] >= session['quiz']['total']:
        return redirect(url_for('quiz_result'))
    return redirect(url_for('quix_page'))

@app.route('/quiz/result')
def quiz_result():
    if 'user' not in session or 'quiz' not in session:
        return redirect(url_for('index_page'))
    res = session['quiz']
    # Auto-reset after showing result once
    score = res['score']
    total = res['total']
    session.pop('quiz', None)
    return render_template('quiz_result.html', score=score, total=total)


#main function
if __name__ == "__main__":
    print("Starting the Python Flask Server.....")
    app.run(port=5000, debug=True)