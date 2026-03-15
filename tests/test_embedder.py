import os,sys
import logging
import cv2
import imagehash
from PIL import Image
from utils.config import Config
from core.security import SecurityEngine
from core.embedder import BifrostEmbedder

if not os.path.exists(Config.LOG_DIR):
    os.makedirs(Config.LOG_DIR)

log_file = os.path.join(Config.LOG_DIR,"embedder_test.log")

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

def calculate_phash_direct(image_path):
    """Utility to get pHash string from a file path."""
    with Image.open(image_path) as img:
        return imagehash.phash(img)

def run_full_pipeline_test(master_filename: str):
    try:
        # 1. Setup and Validation
        Config.validate_app()
        security = SecurityEngine()
        embedder = BifrostEmbedder(alpha=25,block_size=4) # Standard strength

        master_path = os.path.join(Config.IMAGE_DIR, master_filename)
        if not os.path.exists(master_path):
            logger.error(f"File {master_filename} not found in {Config.IMAGE_DIR}")
            return

        # 2. Step 1: Initial Identity Extraction
        logger.info("--- Phase 1: Identity Generation ---")
        original_phash = calculate_phash_direct(master_path)
        tracking_id = "TRK-PIPELINE-2026"

        # 4. Step 2: Bifrost Embedding (DWT-SVD)
        logger.info("--- Phase 2: Mathematical Embedding ---")
        # We modify the embedder logic slightly to ensure it returns the output path
        output_path = embedder.embed(master_path, tracking_id, str(original_phash))
        
        if not output_path or not os.path.exists(output_path):
            raise RuntimeError("Embedding failed to produce an output file.")

        # 5. Step 3: Final Verification & Comparison
        logger.info("--- Phase 3: Final Comparison ---")
        watermarked_phash = calculate_phash_direct(output_path)
        
        # Calculate Hamming Distance (How many bits differ?)
        distance = original_phash - watermarked_phash

        print("\n" + "="*60)
        print("             BIFROST FULL PIPELINE REPORT             ")
        print("="*60)
        print(f"Master Image:         {master_filename}")
        print(f"Output Image:         {os.path.basename(output_path)}")
        print(f"Tracking ID used:     {tracking_id}")
        print("-" * 60)
        print(f"ORIGINAL pHash:       {original_phash}")
        print(f"WATERMARKED pHash:    {watermarked_phash}")
        print(f"HAMMING DISTANCE:     {distance} (Lower is better)")
        print("-" * 60)
        
        if distance == 0:
            print("STATUS: [PERFECT] No perceptual change detected.")
        elif distance <= 4:
            print("STATUS: [EXCELLENT] Watermark is robust and invisible.")
        else:
            print("STATUS: [NOTICEABLE] Consider lowering the 'alpha' parameter.")
        
        print(f"File saved at: {output_path}")
        print("="*60 + "\n")

    except Exception as e:
        logger.error(f"Pipeline Test Failed: {e}", exc_info=True)

if __name__ == "__main__":
    IMAGE_TO_TEST = "stock-image-1.png" 
    run_full_pipeline_test(IMAGE_TO_TEST)