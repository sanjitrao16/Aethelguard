import logging
from services.db.db_connect import db
from utils.models import User,ImageAsset,WatermarkedTransaction

logger = logging.getLogger(__name__)

def establish_db_conn(app):
  with app.app_context():
    try:
      db.session.execute(db.text("SELECT 1"))
      logger.info("Database connection established")
    except Exception as e:
      logger.error(f"Database connection failed: {e}")
      raise

def create_schemas(app):
  with app.app_context():
    try:
      db.create_all()
      logger.info("Database tables created.")
    except Exception as e:
      logger.error(f"Failed to create tables: {e}")
      raise