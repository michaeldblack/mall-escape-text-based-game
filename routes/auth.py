import os
import secrets
from markupsafe import escape
import smtplib
from email.message import EmailMessage
from hashlib import sha256
from flask import Blueprint, request, jsonify, session, current_app, url_for
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Player, Room
from controllers.session_controller import (
    load_player_into_session,
    save_session_to_db,
)

auth_bp = Blueprint('auth', __name__)

CONFIRM_SALT = 'email-confirm-salt'
CONFIRM_MAX_AGE_SECONDS = 3600  # 1 hour expiration

RESET_SALT = 'password-reset-salt'
RESET_MAX_AGE_SECONDS = 1800  # 30 minutes expiration


def _get_serializer():
    return URLSafeTimedSerializer(current_app.config['SECRET_KEY'])


def _pw_fingerprint(password_hash):
    return sha256(password_hash.encode('utf-8')).hexdigest()[:16]


def generate_confirmation_token(email):
    return _get_serializer().dumps(email, salt=CONFIRM_SALT)


def verify_confirmation_token(token, max_age=CONFIRM_MAX_AGE_SECONDS):
    return _get_serializer().loads(token, salt=CONFIRM_SALT, max_age=max_age)


def generate_reset_token(user):
    payload = {'uid': user.id, 'pwf': _pw_fingerprint(user.password_hash)}
    return _get_serializer().dumps(payload, salt=RESET_SALT)


def verify_reset_token(token, max_age=RESET_MAX_AGE_SECONDS):
    return _get_serializer().loads(token, salt=RESET_SALT, max_age=max_age)


def send_email(to_email, subject, body):
    """Sends an email via SMTP if MAIL_SERVER is set; otherwise logs it for local dev."""
    mail_server = os.environ.get('MAIL_SERVER')
    if not mail_server:
        current_app.logger.info(f"[DEV EMAIL] To: {to_email} | Subject: {subject}\n{body}")
        return False

    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = os.environ.get('MAIL_FROM', 'noreply@mall-escape.local')
    msg['To'] = to_email
    msg.set_content(body)

    try:
        port = int(os.environ.get('MAIL_PORT', 587))
        with smtplib.SMTP(mail_server, port) as smtp:
            smtp.starttls()
            mail_user = os.environ.get('MAIL_USERNAME')
            mail_pass = os.environ.get('MAIL_PASSWORD')
            if mail_user and mail_pass:
                smtp.login(mail_user, mail_pass)
            smtp.send_message(msg)
        return True
    except smtplib.SMTPException as exc:
        current_app.logger.error(f"SMTP error sending to {to_email}: {exc}")
        return False

def send_confirmation_email(to_email, confirm_url):
    return send_email(
        to_email,
        'Confirm your Mall Escape account',
        f"Welcome to Mall Escape!\n\n"
        f"Please confirm your email address within 1 hour by opening this link:\n{confirm_url}\n"
    )


@auth_bp.route('/game/save', methods=['POST'])
def save_game():
    if 'player_id' not in session:
        return jsonify({'status': 'error', 'message': 'Not logged in'}), 401
    if save_session_to_db():
        return jsonify({'status': 'success', 'message': 'Your game has been saved.'})
    return jsonify({'status': 'error', 'message': 'Save failed.'}), 500


@auth_bp.route('/game/register', methods=['POST'])
def register():
    """Registers a new user, creates their player character, and issues a time-limited email confirmation link."""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '').strip()
    confirm_password = data.get('confirm_password', '').strip()
    is_single_player = data.get('is_single_player', False)

    if not username or not email or not password or not confirm_password:
        return jsonify({'status': 'error', 'message': 'Username, email, password, and password confirmation are required.'}), 400
    if len(password) < 8:
        return jsonify({'status': 'error', 'message': 'Password must be at least 8 characters long.'}), 400
    if password != confirm_password:
        return jsonify({'status': 'error', 'message': 'Passwords do not match.'}), 400
    if '@' not in email or '.' not in email.split('@')[-1]:
        return jsonify({'status': 'error', 'message': 'Please enter a valid email address.'}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({'status': 'error', 'message': 'Username is already taken.'}), 409

    hashed_pw = generate_password_hash(password)
    new_user = User(
        username=username,
        email=email,
        password_hash=hashed_pw,
        is_confirmed=False
    )
    db.session.add(new_user)
    db.session.commit()

    starting_room = Room.query.filter_by(name="Pretzel Stand").first()
    starting_room_id = starting_room.id if starting_room else None

    new_player = Player(
        user_id=new_user.id,
        is_single_player=is_single_player,
        current_room_id=starting_room_id
    )
    db.session.add(new_player)
    db.session.commit()

    if is_single_player:
        from seed import initialize_single_player_world
        room_map = {room.name: room for room in Room.query.all()}
        initialize_single_player_world(new_player, room_map)

    token = generate_confirmation_token(email)
    confirm_url = url_for('auth.confirm_email', token=token, _external=True)
    emailed = send_confirmation_email(email, confirm_url)

    resp = {
        'status': 'success',
        'message': f'Account created for {username}! Please confirm your email within 1 hour before logging in.',
        'requires_confirmation': True,
        'player_id': new_player.id,
        'is_single_player': new_player.is_single_player,
    }
    if not emailed:
        resp['confirm_url'] = confirm_url

    return jsonify(resp), 201


@auth_bp.route('/game/confirm/<token>', methods=['GET'])
def confirm_email(token):
    """Validates the time-limited confirmation token and activates matching user accounts."""
    wants_json = 'application/json' in (request.headers.get('Accept') or '')
    try:
        email = verify_confirmation_token(token)
    except SignatureExpired:
        msg = 'Confirmation link has expired (links are valid for 1 hour). Please request a new link.'
        if wants_json:
            return jsonify({'status': 'error', 'message': msg}), 400
        return f"<h2>Link Expired</h2><p>{msg}</p><p><a href='/'>Return to Mall Escape</a></p>", 400
    except BadSignature:
        msg = 'Invalid confirmation link.'
        if wants_json:
            return jsonify({'status': 'error', 'message': msg}), 400
        return f"<h2>Invalid Link</h2><p>{msg}</p><p><a href='/'>Return to Mall Escape</a></p>", 400

    users = User.query.filter_by(email=email).all()
    if not users:
        msg = 'No account matches this confirmation link.'
        if wants_json:
            return jsonify({'status': 'error', 'message': msg}), 404
        return f"<h2>Account Not Found</h2><p>{msg}</p>", 404

    for u in users:
        if not u.is_confirmed:
            u.is_confirmed = True
    db.session.commit()

    names = ', '.join(u.username for u in users)
    msg = f'Email confirmed for {names}! You can now log in.'
    if wants_json:
        return jsonify({'status': 'success', 'message': msg}), 200
    return f"<h2>Email Confirmed!</h2><p>{msg}</p><p><a href='/'>Click here to log in to Mall Escape</a></p>", 200


@auth_bp.route('/game/resend-confirmation', methods=['POST'])
def resend_confirmation():
    """Issues a fresh time-limited confirmation link for an unconfirmed account."""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    user = User.query.filter_by(username=username).first()

    if not user or not user.email:
        return jsonify({'status': 'error', 'message': 'Account not found.'}), 404
    if user.is_confirmed:
        return jsonify({'status': 'success', 'message': 'Your email is already confirmed. You can log in.'}), 200

    token = generate_confirmation_token(user.email)
    confirm_url = url_for('auth.confirm_email', token=token, _external=True)
    emailed = send_confirmation_email(user.email, confirm_url)

    resp = {
        'status': 'success',
        'message': f'A new confirmation link has been sent to {user.email}.'
    }
    if not emailed:
        resp['confirm_url'] = confirm_url
    return jsonify(resp), 200


@auth_bp.route('/game/forgot-password', methods=['POST'])
def forgot_password():
    """Sends a 30-minute password reset link for matching username or email without leaking account existence."""
    data = request.get_json() or {}
    identifier = (data.get('identifier') or data.get('username') or data.get('email') or '').strip()
    if not identifier:
        return jsonify({'status': 'error', 'message': 'Username or email is required.'}), 400

    if '@' in identifier:
        matched_users = User.query.filter_by(email=identifier.lower()).all()
    else:
        u = User.query.filter_by(username=identifier).first()
        matched_users = [u] if u else []

    for u in matched_users:
        if not u.email:
            continue
        token = generate_reset_token(u)
        reset_url = url_for('auth.reset_password', token=token, _external=True)
        send_email(
            u.email,
            'Reset your Mall Escape password',
            f"Account: {u.username}\n\n"
            f"Reset your password within 30 minutes by opening this link:\n{reset_url}\n"
        )

    return jsonify({
        'status': 'success',
        'message': 'If an account matches that username or email, a password reset link has been sent.'
    }), 200

@auth_bp.route('/game/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Displays a reset form on GET and updates the user's password hash on POST."""
    try:
        payload = verify_reset_token(token)
    except SignatureExpired:
        return "<h2>Reset Link Expired</h2><p>This reset link expired after 30 minutes. Request a new one.</p>", 400
    except BadSignature:
        return "<h2>Invalid Reset Link</h2><p>This password reset link is invalid.</p>", 400

    user = db.session.get(User, payload.get('uid'))
    if not user or _pw_fingerprint(user.password_hash) != payload.get('pwf'):
        return "<h2>Reset Link Invalid or Already Used</h2><p>Please request a new password reset link.</p>", 400

    if request.method == 'GET':
        if 'csrf_token' not in session:
            session['csrf_token'] = secrets.token_urlsafe(32)
            session.modified = True
        csrf_token = session['csrf_token']
        return f"""
        <h2>Reset Password for {escape(user.username)}</h2>
        <form method="POST">
            <input type="hidden" name="csrf_token" value="{csrf_token}">
            <label>New Password (8+ chars): <input type="password" name="password" required minlength="8"></label><br><br>
            <label>Confirm Password: <input type="password" name="confirm_password" required minlength="8"></label><br><br>
            <button type="submit">Update Password</button>
        </form>
        """, 200

    password = (request.form.get('password') or '').strip()
    confirm_password = (request.form.get('confirm_password') or '').strip()
    submitted_csrf = request.form.get('csrf_token') or ''
    expected_csrf = session.get('csrf_token') or ''

    if not expected_csrf or not secrets.compare_digest(submitted_csrf, expected_csrf):
        return "<p>Invalid or expired form token. Please reload the reset link.</p>", 400
    if len(password) < 8:
        return "<p>Password must be at least 8 characters long.</p><p><a href=''>Go back</a></p>", 400
    if password != confirm_password:
        return "<p>Passwords do not match.</p><p><a href=''>Go back</a></p>", 400

    user.password_hash = generate_password_hash(password)
    session.pop('csrf_token', None)
    db.session.commit()
    return "<h2>Password Updated</h2><p>Your password has been reset. You can now log in.</p><p><a href='/'>Return to Mall Escape</a></p>", 200


@auth_bp.route('/game/login', methods=['POST'])
def login():
    """Authenticates an existing confirmed user and loads their chosen character into the session."""
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    requested_player_id = data.get('player_id') or data.get('character_id')
    is_single_player = data.get('is_single_player')

    user = User.query.filter_by(username=username).first()
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({'status': 'error', 'message': 'Invalid username or password.'}), 401

    if not user.is_confirmed:
        return jsonify({
            'status': 'error',
            'message': 'Please confirm your email address before logging in.',
            'needs_confirmation': True
        }), 403

    if requested_player_id is not None:
        player = Player.query.filter_by(id=requested_player_id, user_id=user.id).first()
        if not player:
            return jsonify({'status': 'error', 'message': 'Character not found for this account.'}), 404
    elif is_single_player is not None:
        player = Player.query.filter_by(user_id=user.id, is_single_player=bool(is_single_player)).first() or Player.query.filter_by(user_id=user.id).first()
    else:
        player = Player.query.filter_by(user_id=user.id).first()

    if not player:
        return jsonify({'status': 'error', 'message': 'No player character found for this account.'}), 404

    session['user_id'] = user.id
    load_player_into_session(player)

    return jsonify({
        'status': 'success',
        'message': f'Welcome back, {user.username}!',
        'player_id': player.id,
        'is_single_player': player.is_single_player
    }), 200


@auth_bp.route('/game/logout', methods=['POST'])
def logout():
    if 'player_id' in session:
        save_session_to_db()
    session.clear()
    return jsonify({'status': 'success', 'message': 'Logged out successfully.'}), 200