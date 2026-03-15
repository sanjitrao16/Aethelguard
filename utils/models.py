from services.db.db_connect import db
from datetime import datetime, UTC
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model, UserMixin):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False) # Added Unique
    email = db.Column(db.String(120), unique=True, nullable=False)    # Added Unique
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(UTC))

    # Helper methods for password security
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class ImageAsset(db.Model):
    __tablename__ = 'image_assets'
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(512), nullable=False)
    # This stores the path for the UI to display the thumbnail
    display_path = db.Column(db.String(512), nullable=True) 
    original_phash = db.Column(db.String(64), nullable=False)
    upload_date = db.Column(db.DateTime, default=lambda: datetime.now(UTC))

class WatermarkedTransaction(db.Model):
    __tablename__ = 'watermarked_transactions'
    id = db.Column(db.Integer, primary_key=True)
    tracking_id = db.Column(db.String(100), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    asset_id = db.Column(db.Integer, db.ForeignKey('image_assets.id'), nullable=False)
    issued_file_path = db.Column(db.String(512), nullable=False)
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(UTC))

    # Relationships
    user = db.relationship('User', backref=db.backref('history', lazy=True))
    asset = db.relationship('ImageAsset', backref=db.backref('downloads', lazy=True))