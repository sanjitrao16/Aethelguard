import os,sys
from dotenv import load_dotenv

class Config:
  LOG_DIR = "./logs"
  LOG_FILE = os.path.join(LOG_DIR,"system.log")
  ISSUED_DIR= "./storage/issued_copies"
  KEYS_DIR = "./keys"

  @classmethod
  def validate_app(cls):
    load_dotenv()
    # Checking if the primary directories exist
    for path in [cls.IMAGE_DIR,cls.ISSUED_DIR]:
        if not os.path.exists(path):
          print("System not initialized. Please create primary directories")
          sys.exit(1)
    
    # Checking if keys are present
    if not os.getenv("AES_KEY") or len(os.getenv("AES_KEY")) not in [16,24,32]:
      print('System not initialized. AES Key must be 16,24 or 32 characters or present.')
      sys.exit(1)
    
    if not os.path.exists(os.getenv("PRIVATE_KEY_PATH")):
      print("System not initialized. RSA Private key missing")
      sys.exit(1)
    
    if not os.getenv("DATABASE_URL"):
      print("System not initialized. Database URL missing")
      sys.exit(1)
    
    return True
    