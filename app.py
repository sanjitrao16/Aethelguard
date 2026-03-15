import os
import logging
from flask import Flask
from flask_login import LoginManager
from services.db.db_connect import db
from services.setup import initialize_system
from utils.models import User
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="[AethelGuard] [%(asctime)s] %(levelname)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

def create_app():
  app = Flask(__name__)
  app.config.from_object("config.FlaskConfig")

  app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv('DATABASE_URL')
  app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

  db.init_app(app)

  login_manager = LoginManager()
  login_manager.init_app(app)
  login_manager.login_view = "auth.login"
  login_manager.login_message = "Please sign in to continue."
  login_manager.login_message_category = "warning"

  @login_manager.user_loader
  def load_user(user_id):
    return User.query.get(int(user_id))
  
  from routes.auth import auth_bp
  from routes.dashboard import dashboard_bp
  from routes.extractor import extractor_bp

  app.register_blueprint(auth_bp)
  app.register_blueprint(dashboard_bp)
  app.register_blueprint(extractor_bp)

  @app.route('/health')
  def health():
    return {"status":"healthy"},200
  
  return app

if __name__ == "__main__":
  app = create_app()

  with app.app_context():
    initialize_system(app)
  app.run(debug=True,port=5000,use_reloader = False)