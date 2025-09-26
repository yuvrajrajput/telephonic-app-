"""
Configuration management for Telephonic App
Handles environment variables and application settings
"""

import os
from dotenv import load_dotenv
from typing import Dict, Any

class Config:
    def __init__(self):
        # Load environment variables from .env file
        load_dotenv()
        
        # Twilio Configuration
        self.TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
        self.TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
        self.TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')
        
        # OpenAI Configuration
        self.OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
        
        # DND Check API
        self.DND_API_KEY = os.getenv('DND_API_KEY')
        self.DND_API_URL = os.getenv('DND_API_URL', 'https://api.dndcheck.com/check')
        
        # Database Configuration
        # Get the absolute path to the database
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        default_db_path = os.path.join(base_dir, 'data', 'telephonic_app.db')
        self.DATABASE_PATH = os.getenv('DATABASE_PATH', default_db_path)
        
        # Application Settings
        self.APP_NAME = os.getenv('APP_NAME', 'Telephonic App')
        self.VERSION = os.getenv('VERSION', '1.0.0')
        self.LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
        
        # Call Settings
        self.MAX_CALL_DURATION = int(os.getenv('MAX_CALL_DURATION', '3600'))  # 1 hour
        self.RECORDING_QUALITY = os.getenv('RECORDING_QUALITY', 'high')
        
        # AI Settings
        self.USE_AI_TRANSCRIPTION = os.getenv('USE_AI_TRANSCRIPTION', 'true').lower() == 'true'
        self.USE_AI_SUMMARY = os.getenv('USE_AI_SUMMARY', 'true').lower() == 'true'
        
    def validate_config(self) -> Dict[str, bool]:
        """Validate that required configuration is present"""
        validation = {
            'twilio_configured': bool(self.TWILIO_ACCOUNT_SID and self.TWILIO_AUTH_TOKEN and self.TWILIO_PHONE_NUMBER),
            'openai_configured': bool(self.OPENAI_API_KEY),
            'dnd_api_configured': bool(self.DND_API_KEY),
            'database_path_set': bool(self.DATABASE_PATH)
        }
        return validation
        
    def get_missing_config(self) -> list:
        """Get list of missing configuration items"""
        missing = []
        validation = self.validate_config()
        
        if not validation['twilio_configured']:
            missing.extend(['TWILIO_ACCOUNT_SID', 'TWILIO_AUTH_TOKEN', 'TWILIO_PHONE_NUMBER'])
        if not validation['openai_configured']:
            missing.append('OPENAI_API_KEY')
        if not validation['dnd_api_configured']:
            missing.append('DND_API_KEY')
            
        return missing
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary (excluding sensitive data)"""
        return {
            'app_name': self.APP_NAME,
            'version': self.VERSION,
            'log_level': self.LOG_LEVEL,
            'database_path': self.DATABASE_PATH,
            'max_call_duration': self.MAX_CALL_DURATION,
            'recording_quality': self.RECORDING_QUALITY,
            'use_ai_transcription': self.USE_AI_TRANSCRIPTION,
            'use_ai_summary': self.USE_AI_SUMMARY,
            'dnd_api_url': self.DND_API_URL
        }

# Global config instance
config = Config()
