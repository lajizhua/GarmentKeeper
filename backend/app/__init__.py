import os
from flask import Flask
from flask_caching import Cache
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from config import config
from app.models import db
from app.routes import register_routes

migrate = Migrate()
cache = Cache()

def create_app(config_name=None):
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'default')

    app = Flask(__name__)
    app.config.from_object(config[config_name])

    CORS(app, resources={r"/api/*": {"origins": "*"}})
    JWTManager(app)
    db.init_app(app)
    cache.init_app(app)
    from app.services.cache_service import CacheService
    CacheService.init(cache)
    migrate.init_app(app, db)

    register_routes(app)

    with app.app_context():
        db.create_all()
        create_default_admin()

    return app

def create_default_admin():
    from app.models.user import User

    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            nickname='管理员',
            is_admin=True
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print('默认管理员账号已创建: admin / admin123')
