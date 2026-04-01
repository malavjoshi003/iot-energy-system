from flask import Flask
from flask_cors import CORS
from models import init_db, seed_users
from auth import auth_bp
from routes import api_bp
from simulator import start_simulator


def create_app():
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp)

    # Initialize database and seed users
    with app.app_context():
        init_db()
        seed_users()
        print("Database initialized and users seeded")

    return app


if __name__ == "__main__":
    app = create_app()
    start_simulator()
    print("Flask server starting on http://127.0.0.1:5000")
    app.run(debug=False, port=5000, threaded=True)
