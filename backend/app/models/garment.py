from datetime import datetime
from app.models import db

class Garment(db.Model):
    __tablename__ = 'garments'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=True)
    brand = db.Column(db.String(100), nullable=True)
    size = db.Column(db.String(20), nullable=True)
    season = db.Column(db.String(20), nullable=True)
    category = db.Column(db.String(50), nullable=True)
    color = db.Column(db.String(50), nullable=True)
    style = db.Column(db.String(50), nullable=True)
    material = db.Column(db.String(50), nullable=True)
    features = db.Column(db.Text, nullable=True)
    ai_metadata = db.Column(db.JSON, nullable=True)
    embedding_id = db.Column(db.String(100), nullable=True)
    analyzed_at = db.Column(db.DateTime, nullable=True)
    purchase_date = db.Column(db.Date, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    image_path = db.Column(db.String(255), nullable=False)
    image_filename = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.name,
            'brand': self.brand,
            'size': self.size,
            'season': self.season,
            'category': self.category,
            'color': self.color,
            'style': self.style,
            'material': self.material,
            'features': self.features,
            'purchase_date': self.purchase_date.isoformat() if self.purchase_date else None,
            'notes': self.notes,
            'image_path': self.image_path,
            'image_filename': self.image_filename,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def apply_ai_analysis(self, analysis):
        """Apply AI analysis results to this garment's fields."""
        if not analysis or 'error' in analysis:
            return

        if analysis.get('name') and not self.name:
            self.name = analysis['name']
        if analysis.get('category') and not self.category:
            self.category = analysis['category']
        if analysis.get('season') and not self.season:
            self.season = analysis['season']
        if analysis.get('brand') and not self.brand:
            self.brand = analysis['brand']
        if analysis.get('color'):
            self.color = analysis['color']
        if analysis.get('style'):
            self.style = analysis['style']
        if analysis.get('material'):
            self.material = analysis['material']
        if analysis.get('features'):
            self.features = analysis['features']

        self.ai_metadata = analysis
        self.analyzed_at = datetime.utcnow()
