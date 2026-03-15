import os, sys
import logging
from utils.config import Config
from core.security import SecurityEngine
from core.extractor import HeimdallExtractor

# ── Logging setup ──────────────────────────────────────────────────────────────
if not os.path.exists(Config.LOG_DIR):
    os.makedirs(Config.LOG_DIR)

log_file = os.path.join(Config.LOG_DIR, "extractor_test.log")

logging.basicConfig(
    level=logging.INFO,
    format='[AethelGuard] [%(asctime)s] %(message)s',
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(log_file),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def run_forensic_test(issued_filename: str,master_filename: str):
    """
    Tests the Heimdall extractor by recovering and verifying the watermark
    from a real issued image. Blind extraction — no master image required.
    """
    try:
        master_path = os.path.join(Config.IMAGE_DIR, master_filename)

        if not os.path.exists(master_path):
            logger.error(f"Master image not found: {master_path}")
            return
        # Step 1: Initialize
        security = SecurityEngine()

        # alpha and block_size MUST match the embedder (BifrostEmbedder defaults)
        extractor = HeimdallExtractor(alpha=25, block_size=4)

        leaked_path = os.path.join(Config.ISSUED_DIR, issued_filename)

        if not os.path.exists(leaked_path):
            logger.error(f"Issued image not found: {leaked_path}")
            return

        # Step 2: Phase 1 — Signal Extraction
        logger.info(f"--- ANALYZING: {issued_filename} ---")

        package = extractor.extract(leaked_path,master_path)

        if not package:
            logger.error("Failed to extract any signal from the pixels.")
            return

        logger.info(f"Raw package recovered: {package}...")   # don't log the full blob
        logger.info(f"Package parts: {len(package.split('.'))} (expected 2: enc_blob.signature)")

        # Step 3: Phase 2 — Cryptographic Verification 
        logger.info("Signal recovered. Verifying digital signature...")
        result = security.verify_and_decrypt(package)

        # Step 4: Print Forensic Report
        if result:
            tracking_id, original_phash = result
            print("\n" + "█" * 60)
            print("         HEIMDALL FORENSIC REPORT")
            print("█" * 60)
            print(f"  VERDICT:       [AUTHENTIC WATERMARK FOUND]")
            print(f"  TRACKING ID:   {tracking_id}")
            print(f"  LINKED PHASH:  {original_phash}")
            print(f"  STATUS:        Traitor successfully identified.")
            print("█" * 60 + "\n")
        else:
            print("\n" + "!" * 60)
            print("         HEIMDALL FORENSIC REPORT")
            print("!" * 60)
            print(f"  VERDICT:       [FORGERY OR TAMPERED DATA]")
            print(f"  DETAILS:       Signature check failed.")
            print(f"                 Image may be altered or not from AethelGuard.")
            print("!" * 60 + "\n")

    except Exception as e:
        logger.error(f"Forensic test failed: {e}", exc_info=True)


if __name__ == "__main__":
    ISSUED_FILE = "tampered.png"
    MASTER_FILE = "stock-image-1.png"

    run_forensic_test(ISSUED_FILE, MASTER_FILE)