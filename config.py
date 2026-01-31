import os
from dotenv import load_dotenv
from urllib.parse import quote_plus

load_dotenv()

class Config:
    # Configuración básica
    SECRET_KEY = os.getenv('SECRET_KEY', 'clave-secreta-desarrollo')
    
    # Variables de conexión MySQL
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_PORT = os.getenv('DB_PORT', '3306')
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    DB_NAME = os.getenv('DB_NAME', 'hoteleria')
    
    # Construir URI de MySQL correctamente como atributo estático
    @property
    def SQLALCHEMY_DATABASE_URI(self):
        encoded_password = quote_plus(self.DB_PASSWORD)
        return f"mysql+pymysql://{self.DB_USER}:{encoded_password}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = os.getenv('SQLALCHEMY_ECHO', 'False').lower() == 'true'
    
    # Configuración Flask-Login
    LOGIN_VIEW = 'auth.login'
    REMEMBER_COOKIE_DURATION = 3600  # 1 hora
    SESSION_PROTECTION = 'strong'
    
    # Configuración aplicación
    DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    TEMPLATES_AUTO_RELOAD = True

class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_ECHO = True

class ProductionConfig(Config):
    DEBUG = False
    SESSION_PROTECTION = 'strong'
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = True

class TestingConfig(Config):
    TESTING = True
    DB_NAME = os.getenv('TEST_DB_NAME', 'test_hoteleria')
    WTF_CSRF_ENABLED = False
    
    @property
    def SQLALCHEMY_DATABASE_URI(self):
        encoded_password = quote_plus(self.DB_PASSWORD)
        db_name = os.getenv('TEST_DB_NAME', 'test_hoteleria')
        return f"mysql+pymysql://{self.DB_USER}:{encoded_password}@{self.DB_HOST}:{self.DB_PORT}/{db_name}?charset=utf8mb4"

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}