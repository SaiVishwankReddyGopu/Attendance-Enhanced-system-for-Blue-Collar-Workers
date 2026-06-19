# config.py - Application Configuration

import os

class Config:
    # Flask secret key for session management
    SECRET_KEY = 'myattendancesystem2024'

    # MySQL Database Configuration
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_USER = os.environ.get('DB_USER', 'root')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', 'root')
    DB_NAME = os.environ.get('DB_NAME', 'attendance_db')

    # OpenAI API Key for GenAI features
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', 'your-openai-api-key-here')

    # ML Model path
    MODEL_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'ML', 'attendance_model.pkl')

    # CORS settings
    CORS_ORIGINS = ["http://localhost", "http://127.0.0.1", "null", "*"]