from instagrapi import Client
import time

# Store sessions per username
session_cache = {}

# Store stop flags per username
stop_flags = {}

# Temporary cache for clients waiting verification
challenge_sessions = {}

def login_with_challenge(username, password):
    cl = Client()
    try:
        cl.login(username, password)
        session_cache[username] = cl
        return {"status": "LOGGED_IN", "session": cl}
    except Exception as e:
        if 'challenge_required' in str(e):
            try:
                
                challenge_sessions[username] = cl  # store client temporarily
                return {"status": "CHALLENGE_REQUIRED", "session": cl}
            except Exception as ce:
                return {"status": "FAILED", "message": f"Challenge step failed: {ce}"}
        return {"status": "FAILED", "message": str(e)}

def verify_code(username, code):
    try:
        cl = challenge_sessions.get(username)
        if not cl:
            return False
        cl.challenge_send_security_code(code)
        if cl.user_id:
            session_cache[username] = cl  # Save permanently after successful login
            challenge_sessions.pop(username, None)  # Remove from temp
            return True
        return False
    except Exception as e:
        print("Verification failed:", e)
        return False

def comment_with_targets(username, client, targets, message, interval, log_callback=None):
    stop_flags[username] = False  # Reset stop flag

    def log(msg):
        if log_callback:
            log_callback(msg)
        else:
            print(msg)

    try:
        while not stop_flags.get(username, False):  # Loop until stopped
            for i, target_username in enumerate(targets):
                if stop_flags.get(username, False):
                    log(f"🛑 {username} → Stopped during round.")
                    return

                try:
                    user_id = client.user_id_from_username(target_username)
                    media_list = client.user_medias(user_id, 5)  # Comment on last 5 posts

                    if not media_list:
                        log(f"{target_username} → No media found ❌")
                        continue

                    for j, media in enumerate(media_list):
                        if stop_flags.get(username, False):
                            log(f"🛑 {username} → Stopped while commenting on {target_username}.")
                            return

                        msg = message if isinstance(message, str) else message[i % len(message)]
                        try:
                            client.media_comment(media.id, msg)
                            log(f"{target_username} → Commented on post {j+1} ✅")
                        except Exception as ce:
                            log(f"{target_username} → Failed to comment on post {j+1} ❌ ({ce})")

                        time.sleep(interval)

                except Exception as e:
                    log(f"{target_username} → Failed ❌ ({e})")

            log(f"✅ {username} → Round complete. Restarting...\n")
            time.sleep(10)

    except Exception as e:
        log(f"🚨 Error in comment_with_targets ({username}): {e}")

def stop_commenting(username):
    stop_flags[username] = True
    print(f"🛑 Stop flag set for {username}.")

