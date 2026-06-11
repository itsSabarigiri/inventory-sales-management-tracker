"""
Configuration File for Inventory & Sales Management Tracker
This file contains all configuration settings for the Flask application
"""

import os
from datetime import timedelta

# Base directory configuration
basedir = os.path.abspath(os.path.dirname(__file__))

# Flask Application Settings
class Config:
    """Main configuration class for the application"""
    
    # Secret key for session management and password hashing
    # IMPORTANT: Change this to a random string in production!
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # MySQL Database Configuration
    # Replace with your MySQL credentials
    MYSQL_HOST = os.environ.get('MYSQL_HOST') or 'localhost'
    MYSQL_USER = os.environ.get('MYSQL_USER') or 'root'
    MYSQL_PASSWORD = 'root'
    MYSQL_DATABASE = 'inventory_sales_db'
    
    # Database connection string for SQLAlchemy
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        f'mysql+mysqlconnector://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}/{MYSQL_DATABASE}'
    )
    
    # Database setting to track modifications
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Session timeout: 1 hour
    SESSION_TIMEOUT = timedelta(hours=1)
    
    # Low stock threshold - products below this show warning
    LOW_STOCK_THRESHOLD = 10
    
    LOGIN_URL = '/login'
    LOGOUT_URL = '/logout'
    LOGIN_VIEW = 'login'

class DevelopmentConfig(Config):
    """Configuration for development environment"""
    DEBUG = True

class ProductionConfig(Config):
    """Configuration for production environment"""
    DEBUG = False

# Choose configuration based on environment
config_choice = {
    'development': DevelopmentConfig,
    'production': ProductionConfig
}

current_config = config_choice.get(
    os.environ.get('FLASK_ENV', 'development'),
    DevelopmentConfig
)