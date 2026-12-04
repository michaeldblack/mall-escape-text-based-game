from datetime import timedelta
import os
import secrets
import time
from flask import Flask, session, render_template, request, jsonify
from flask_session import Session

from controllers.session_controller import save_session_to_db
from controllers.combat_controller import load_spell_catalog
from models import db, Room, Exit

app = Flask(__name__)

# Security: Load SECRET_KEY from environment; never use a predictable hardcoded secret
secret_key = os.environ.get('SECRET_KEY')
if not secret_key:
    secret_key = secrets.token_hex(32)
    app.logger.warning("SECRET_KEY env var not set; generated ephemeral key for this process.")
app.config['SECRET_KEY'] = secret_key

app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'postgresql://user:pass@host/db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Secure session cookie settings
is_production = os.environ.get('FLASK_ENV') == 'production' or os.environ.get('HTTPS') == '1'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = is_production

# Server-side sessions: Redis on AWS, SQLAlchemy locally
REDIS_URL = os.environ.get('REDIS_URL')
if REDIS_URL:
    import redis
    app.config['SESSION_TYPE'] = 'redis'
    app.config['SESSION_REDIS'] = redis.from_url(REDIS_URL)
else:
    app.config['SESSION_TYPE'] = 'sqlalchemy'
    app.config['SESSION_SQLALCHEMY'] = db
app.config['SESSION_PERMANENT'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=2)

# Initialize database with app
db.init_app(app)

from routes.movement import movement_bp
app.register_blueprint(movement_bp)

from routes.combat import combat_bp
app.register_blueprint(combat_bp)

from routes.auth import auth_bp
app.register_blueprint(auth_bp)

from routes.items import items_bp
app.register_blueprint(items_bp)

from routes.stats import stats_bp
app.register_blueprint(stats_bp)

if not hasattr(app, 'session_interface') or app.session_interface is None or type(app.session_interface).__name__ == 'SecureCookieSessionInterface':
    Session(app)


def get_csrf_token():
    """Returns the current session's CSRF token, creating one if needed."""
    if 'csrf_token' not in session:
        session['csrf_token'] = secrets.token_urlsafe(32)
        session.modified = True
    return session['csrf_token']


@app.route('/game/csrf', methods=['GET'])
def csrf_token_endpoint():
    """Provides the session CSRF token to the browser client."""
    return jsonify({'status': 'success', 'csrf_token': get_csrf_token()})


@app.before_request
def verify_csrf():
    """Enforces CSRF token on all state-changing requests from browsers."""
    if app.config.get('TESTING') and not app.config.get('ENFORCE_CSRF_IN_TESTS'):
        return
    if request.method in ('POST', 'PUT', 'PATCH', 'DELETE'):
        expected = session.get('csrf_token')
        provided = request.headers.get('X-CSRF-Token') or request.form.get('csrf_token')
        if not expected or not provided or not secrets.compare_digest(expected, provided):
            return jsonify({'status': 'error', 'message': 'Invalid or missing CSRF token.'}), 403


@app.after_request
def add_security_headers(response):
    """Adds standard defensive HTTP headers to every response."""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    return response


# Autosave logic: If the player has been idle for more than AUTOSAVE_SECONDS, save their session to the database.
AUTOSAVE_SECONDS = 30 * 60


@app.before_request
def autosave_if_due():
    if 'player_id' in session:
        if time.time() - session.get('last_saved', 0) >= AUTOSAVE_SECONDS:
            save_session_to_db()


# Load the world catalog into memory on startup
ROOMS = {}  # room_id -> {'name', 'description', 'exits': {direction: room_id}}


def load_world_catalog():
    load_spell_catalog()
    for room in Room.query.all():
        ROOMS[room.id] = {'name': room.name, 'description': room.description, 'exits': {}}
    for ex in Exit.query.all():
        ROOMS[ex.room_id]['exits'][ex.direction.lower()] = ex.destination_room_id


@app.route('/')
def index():
    """Serves the Mall Escape browser interface and initializes a CSRF token."""
    if not ROOMS:
        load_world_catalog()
    return render_template('index.html', csrf_token=get_csrf_token())


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        load_world_catalog()
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')