import os
import logging
import cv2
import numpy as np
import pywt
from typing import Optional

from utils.config import Config
from core.security import SecurityEngine

logger = logging.getLogger(__name__)


class BifrostEmbedder:
    """
    Bifrost DWT-SVD watermark embedder.
    Embeds an encrypted + signed payload into the Y (luminance) channel.
    """

    def __init__(self, alpha: float = 25, block_size: int = 4):
        # alpha must match exactly between embedder and extractor
        self.alpha = alpha
        self.block_size = block_size
        self.security = SecurityEngine()

        # Delimiter to mark end of payload in the bit stream
        self._DELIMITER = '\x00'

    def _string_to_bits(self, data: str) -> np.ndarray:
        """
        Converts a UTF-8 string into a flat binary numpy array.
        Appends a null terminator so the extractor knows where to stop.
        """
        try:
            data_with_term = data + self._DELIMITER
            # encode to bytes first, then to bits
            # This handles any ASCII/base64 character correctly
            byte_data = data_with_term.encode('ascii')
            bits = []
            for byte in byte_data:
                for bit_pos in range(7, -1, -1):
                    bits.append((byte >> bit_pos) & 1)
            result = np.array(bits, dtype=np.uint8)
            logger.info(f"Payload: {len(data)} chars - {len(result)} bits to embed")
            print(result)
            return result
        except Exception as e:
            logger.error(f"String to bits conversion failed: {e}")
            raise

    def _get_capacity(self, image_path: str) -> int:
        """Returns how many bits this image can hold given current block_size."""
        img = cv2.imread(image_path)
        if img is None:
            return 0
        h, w = img.shape[:2]

        # LL band is half the size in each dimension
        ll_h, ll_w = h // 2, w // 2
        blocks_h = ll_h // self.block_size
        blocks_w = ll_w // self.block_size
        return blocks_h * blocks_w

    def embed(
        self,
        master_path: str,
        tracking_id: str,
        phash: str,
    ) -> Optional[str]:
        """
        Full embedding pipeline:
          payload → encrypt+sign → bits → DWT → SVD block modulation → IDWT → save
        """
        try:
            # Generate the Bifrost package (encrypt + sign) 
            package = self.security.generate_bifrost_package(tracking_id, phash)
            logger.info(f"Bifrost package generated. Parts: {len(package.split('.'))}")

            # Convert payload to bits 
            bits = self._string_to_bits(package)
            n_bits = len(bits)

            # ── Step 3: Load image 
            img = cv2.imread(master_path)
            if img is None:
                raise FileNotFoundError(f"Cannot read image: {master_path}")

            # Step 4: Convert to YUV, extract Y channel 
            img_yuv = cv2.cvtColor(img, cv2.COLOR_BGR2YUV).astype(np.float32)
            y_channel = img_yuv[:, :, 0]

            # Step 5: DWT on Y channel
            # 'haar' wavelet, 1 level → produces LL, LH, HL, HH
            coeffs = pywt.dwt2(y_channel, 'haar')
            LL, (LH, HL, HH) = coeffs

            # Step 6: Check capacity
            h, w = LL.shape
            max_bits = (h // self.block_size) * (w // self.block_size)
            if n_bits > max_bits:
                raise ValueError(
                    f"Payload too large: need {n_bits} bits, "
                    f"image can hold {max_bits} bits. "
                    f"Use a larger image or reduce payload size."
                )
            logger.info(f"Capacity check: {n_bits}/{max_bits} bits used.")

            # Step 7: Block-based SVD embedding into LL band
            bit_idx = 0
            for i in range(0, h - self.block_size + 1, self.block_size):
                for j in range(0, w - self.block_size + 1, self.block_size):
                    if bit_idx >= n_bits:
                        break

                    block = LL[i:i + self.block_size, j:j + self.block_size].copy()
                    U, s, Vh = np.linalg.svd(block, full_matrices=False)

                    # Encode bit into the dominant singular value
                    # bit=1 → increase s[0] by alpha
                    # bit=0 → decrease s[0] by alpha
                    if bits[bit_idx] == 1:
                        s[0] += self.alpha
                    else:
                        s[0] -= self.alpha

                    # Reconstruct the block from modified singular values
                    LL[i:i + self.block_size, j:j + self.block_size] = (
                        U @ np.diag(s) @ Vh
                    )
                    bit_idx += 1

                if bit_idx >= n_bits:
                    break

            logger.info(f"Embedding complete: {bit_idx} bits embedded.")

            # Step 8: IDWT — reconstruct Y channel
            new_y = pywt.idwt2((LL, (LH, HL, HH)), 'haar')

            # Clip to valid uint8 range
            new_y = np.clip(new_y, 0, 255)

            new_y = new_y[:y_channel.shape[0], :y_channel.shape[1]]

            img_yuv[:, :, 0] = new_y
            img_yuv = img_yuv.astype(np.uint8)
            final_img = cv2.cvtColor(img_yuv, cv2.COLOR_YUV2BGR)

            # Step 9: Save watermarked image
            output_path = os.path.join(
                Config.ISSUED_DIR, f"issued_{tracking_id}.png"
            )
            # Use PNG to avoid lossy compression destroying the watermark
            cv2.imwrite(output_path, final_img)

            logger.info(f"Watermarked image saved: {output_path}")
            return os.path.abspath(output_path)

        except Exception as e:
            logger.error(f"Embedding pipeline failed: {e}", exc_info=True)
            return None