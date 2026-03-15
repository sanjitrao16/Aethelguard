import os

class FlaskConfig:
    SECRET_KEY         = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-in-prod")
    MAX_CONTENT_LENGTH = 100 * 1024 * 1024   # 100 MB upload cap
    ADMIN_PASSWORD     = os.environ.get("ADMIN_PASSWORD", "admin-change-this")