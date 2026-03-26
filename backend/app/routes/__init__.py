from app.routes.auth import auth_bp
from app.routes.admin import admin_bp
from app.routes.garment import garment_bp
from app.routes.recommend import recommend_bp
from app.routes.agent import agent_bp
from app.routes.pet import pet_bp


def register_routes(app):
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(garment_bp, url_prefix="/api/garments")
    app.register_blueprint(recommend_bp, url_prefix="/api/recommend")
    app.register_blueprint(agent_bp, url_prefix="/api/agent")
    app.register_blueprint(pet_bp, url_prefix="/api/pet")
