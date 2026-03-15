import os,sys
import logging
from PIL import Image
import imagehash
from core.security import SecurityEngine
from utils.config import (Config)

if not os.path.exists(Config.LOG_DIR):
    os.makedirs(Config.LOG_DIR)

log_file = os.path.join(Config.LOG_DIR,"security_test.log")

logging.basicConfig(
  level = logging.INFO,
  format='[AethelGuard] [%(asctime)s] %(message)s',
  datefmt="%Y-%m-%d %H:%M:%S",
  handlers=[
    logging.FileHandler(log_file),
    logging.StreamHandler(sys.stdout)
  ]
)

logger = logging.getLogger(__name__)
logger.info("Created logs/ directory")

def test_payload_generation(image_name: str):
    try:
        # 1. Initialize Engines
        Config.validate_app()
        engine = SecurityEngine()
        
        # 2. Define Input Path
        image_path = os.path.join(Config.IMAGE_DIR, image_name)
        if not os.path.exists(image_path):
            logger.error(f"Test image not found at {image_path}. Please add an image to storage/masters/")
            return

        # 3. Step 1: Calculate pHash (The Image Identity)
        logger.info(f"Step 1: Calculating pHash for {image_name}...")
        with Image.open(image_path) as img:
            phash_val = str(imagehash.phash(img))
        logger.info(f"pHash Generated: {phash_val}")

        # 4. Step 2: Define a Tracking ID (The Traitor Trace)
        test_tracking_id = "TRK-2026-X99"
        logger.info(f"Step 2: Assigning Tracking ID: {test_tracking_id}")

        # 5. Step 3: Generate the Bifrost Package (Encrypt then Sign)
        logger.info("Step 3: Encrypting and Signing Payload...")
        bifrost_package = engine.generate_bifrost_package(test_tracking_id, phash_val)
        
        # 6. Verification & Output
        encrypted_part, signature_part = bifrost_package.split('.')
        
        print("\n" + "="*50)
        print("          BIFROST SECURITY TEST REPORT          ")
        print("="*50)
        print(f"INPUT IMAGE:    {image_name}")
        print(f"TRACKING ID:    {test_tracking_id}")
        print(f"PHASH VALUE:    {phash_val}")
        print("-" * 50)
        print(f"ENCRYPTED DATA: {encrypted_part[:30]}... (Base64)")
        print(f"RSA SIGNATURE:  {signature_part[:30]}... (Base64)")
        print("-" * 50)
        print(f"TOTAL PACKAGE LENGTH: {len(bifrost_package)} characters")
        print("="*50)

        # 7. Consistency Checks
        if len(encrypted_part) > 0 and len(signature_part) > 0:
            logger.info("VALIDATION: Package components generated successfully.")
        else:
            logger.error("VALIDATION: Component generation failed.")

    except Exception as e:
        logger.error(f"Security Pipeline Test Failed: {e}")

if __name__ == "__main__":
    test_payload_generation("stock-image-1.jpg")