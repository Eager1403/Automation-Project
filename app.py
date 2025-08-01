# app.py
from flask import Flask, render_template, request, jsonify
from ig__bot import login_with_challenge, verify_code, comment_with_targets, stop_commenting
import threading
import time

app = Flask(__name__)

# Active login sessions
active_sessions = {}
# Active background threads
comment_threads = {}

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')

    response = login_with_challenge(username, password)
    if response['status'] == 'CHALLENGE_REQUIRED':
        active_sessions[username] = response['session']
        return jsonify({"status": "CHALLENGE_REQUIRED"})
    elif response['status'] == 'FAILED':
        return jsonify({"status": "FAILED", "message": response.get('message', 'Unknown error')})
    else:
        active_sessions[username] = response['session']
        return jsonify({"status": "LOGGED_IN"})

@app.route('/verify', methods=['POST'])
def verify():
    data = request.json
    username = data.get('username')
    code = data.get('code')

    session = active_sessions.get(username)
    if not session:
        return jsonify({"status": "FAILED", "message": "No active session for this user."})

    verified = verify_code(session, code)
    if verified:
        return jsonify({"status": "VERIFIED"})
    else:
        return jsonify({"status": "FAILED", "message": "Verification code failed."})

@app.route('/start', methods=['POST'])
def start():
    data = request.json
    username = data.get('username')
    targets = data.get('targets')
    message = data.get('message')
    interval = int(data.get('interval', 5))

    if not targets or not isinstance(targets, list):
        return jsonify({"status": "FAILED", "message": "No target usernames provided."})

    session = active_sessions.get(username)
    if not session:
        return jsonify({"status": "FAILED", "message": "User not logged in."})

    if username in comment_threads and comment_threads[username].is_alive():
        stop_commenting(username)
        time.sleep(2)

    def emit_log(msg):
        print(msg)

    thread = threading.Thread(
        target=comment_with_targets,
        args=(username, session, targets, message, interval, emit_log)
    )
    thread.daemon = True
    thread.start()
    comment_threads[username] = thread

    return jsonify({"status": "STARTED"})

@app.route('/stop', methods=['POST'])
def stop():
    data = request.json
    username = data.get('username')

    if username in active_sessions:
        stop_commenting(username)
        return jsonify({"status": "STOPPED"})
    else:
        return jsonify({"status": "FAILED", "message": "No active session found."})

if __name__ == '__main__':
    app.run(debug=True)
    app.run(debug=True)
