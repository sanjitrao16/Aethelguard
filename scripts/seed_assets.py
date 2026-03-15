import os
import logging
import imagehash
from PIL import Image
from typing import Optional

from app import create_app
from services.db.db_connect import db
from utils.models import ImageAsset

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AssetSeeder:
    def __init__(self, master_dir: str = 'static/images'):
        self.master_dir = master_dir
        self.supported_extensions = ('.png', '.jpg', '.jpeg')

        if not os.path.exists(self.master_dir):
            logger.error(f"Master directory '{self.master_dir}' does not exist.")
            raise FileNotFoundError(f"Directory not found: {self.master_dir}")

    def calculate_phash(self, image_path: str) -> Optional[str]:
        try:
            with Image.open(image_path) as img:
                return str(imagehash.phash(img))
        except Exception as e:
            logger.error(f"Failed to calculate pHash for {image_path}: {e}")
            return None

    def sync_assets(self):
        app = create_app()
        
        with app.app_context():
            logger.info("Starting Asset Synchronization...")
            
            try:
                files = [f for f in os.listdir(self.master_dir) 
                         if f.lower().endswith(self.supported_extensions)]
            except Exception as e:
                logger.error(f"Could not read directory: {e}")
                return

            if not files:
                logger.warning("No valid images found in the master directory.")
                return

            new_entries = 0
            for filename in files:
                file_path = os.path.join(self.master_dir, filename)
                
                existing_asset = ImageAsset.query.filter_by(filename=filename).first()
                if existing_asset:
                    continue

                logger.info(f"Processing new asset: {filename}")
                phash_val = self.calculate_phash(file_path)
                
                if phash_val:
                    try:
                        new_asset = ImageAsset(
                            filename=filename,
                            file_path=os.path.abspath(file_path),
                            display_path=f"images/{filename}",
                            original_phash=phash_val
                        )
                        db.session.add(new_asset)
                        new_entries += 1
                    except Exception as e:
                        logger.error(f"Database error while adding {filename}: {e}")
                        db.session.rollback()

            if new_entries > 0:
                db.session.commit()
                logger.info(f"Successfully registered {new_entries} new assets.")
            else:
                logger.info("Database is already up to date.")

if __name__ == "__main__":
    seeder = AssetSeeder()
    seeder.sync_assets()