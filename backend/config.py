import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key')
    JWT_SECRET_KEY = os.getenv('JWT_SECRET_KEY', 'jwt-dev-secret-key')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(seconds=int(os.getenv('JWT_ACCESS_TOKEN_EXPIRES', 604800)))

    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'mysql+pymysql://root:password@localhost:3306/garment_keeper')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.getenv('UPLOAD_FOLDER', 'uploads'))
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', 5 * 1024 * 1024))
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

    # AI Configuration
    AI_ENABLED = os.getenv('AI_ENABLED', 'false').lower() == 'true'
    AI_API_URL = os.getenv('AI_API_URL', 'https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions')
    AI_API_KEY = os.getenv('AI_API_KEY', '')
    AI_MODEL = os.getenv('AI_MODEL', 'qwen-vl-plus')

    # Weather API Configuration (和风天气 or OpenWeatherMap)
    WEATHER_PROVIDER = os.getenv('WEATHER_PROVIDER', 'qweather')  # qweather or openweathermap
    WEATHER_API_KEY = os.getenv('WEATHER_API_KEY', '')
    WEATHER_API_URL = os.getenv('WEATHER_API_URL', 'https://devapi.qweather.com/v7/weather/now')
    WEATHER_GEO_URL = os.getenv('WEATHER_GEO_URL', 'https://geoapi.qweather.com/v2/city/lookup')

    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    CACHE_TYPE = 'RedisCache'
    CACHE_REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
    CACHE_DEFAULT_TIMEOUT = 300
    CACHE_WEATHER_TTL = int(os.getenv('CACHE_WEATHER_TTL', 21600))
    CACHE_PREFS_TTL = int(os.getenv('CACHE_PREFS_TTL', 3600))
    CACHE_GARMENTS_TTL = int(os.getenv('CACHE_GARMENTS_TTL', 300))

    # ChromaDB / Embedding Configuration
    CHROMA_PERSIST_DIR = os.getenv('CHROMA_PERSIST_DIR', os.path.join(
        os.path.dirname(os.path.abspath(__file__)), 'chroma_db'))
    EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL', 'text-embedding-v3')
    SEMANTIC_CACHE_THRESHOLD = float(os.getenv('SEMANTIC_CACHE_THRESHOLD', '0.90'))
    SEMANTIC_CACHE_TTL = int(os.getenv('SEMANTIC_CACHE_TTL', 7200))  # 2 hours

class DevelopmentConfig(Config):
    DEBUG = True

class ProductionConfig(Config):
    DEBUG = False

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}
