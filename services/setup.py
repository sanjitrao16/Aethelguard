import os
import sys
import logging
from datetime import datetime
from utils.config import Config;
from services.db.init_db import (establish_db_conn, create_schemas)
from services.generate_keys import generate_security_keys

if not os.path.exists(Config.LOG_DIR):
  os.makedirs(Config.LOG_DIR)

logging.basicConfig(
  level = logging.INFO,
  format='[AethelGuard] [%(asctime)s] %(message)s',
  datefmt="%Y-%m-%d %H:%M:%S",
  handlers=[
    logging.FileHandler(Config.LOG_FILE),
    logging.StreamHandler(sys.stdout)
  ]
)

logger = logging.getLogger(__name__)

def initialize_system(app):
  try:
    _setup_dirs()
    generate_security_keys()
    establish_db_conn(app)
    create_schemas(app)
  except Exception as e:
    logger.critical(f"Startup Failed: {str(e)}")
    sys.exit(1)

def _setup_dirs():
  dirs = [Config.ISSUED_DIR,Config.KEYS_DIR]
  for d in dirs:
    if not os.path.exists(d):
      os.makedirs(d)
      logger.info(f"Created directory: {d}")