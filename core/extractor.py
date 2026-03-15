import logging
import cv2
import numpy as np
import pywt
from typing import Optional

logger = logging.getLogger(__name__)


class HeimdallExtractor:
    """
    Heimdall DWT-SVD watermark extractor engine.
    Reference-based: uses the master (original) image to compute
    the exact singular value delta, giving a reliable bit decision.
    """

    def __init__(self, alpha: float = 25, block_size: int = 4):
        self.alpha = alpha
        self.block_size = block_size
        self._DELIMITER = '\x00'

    def _bits_to_string(self, bits: np.ndarray) -> Optional[str]:
        """
        Converts flat binary array back to UTF-8 string.
        Stops at the first null terminator byte.
        """
        if len(bits) % 8 != 0:
            bits = bits[:len(bits) - (len(bits) % 8)]

        chars = []
        for byte_start in range(0, len(bits), 8):
            byte_bits = bits[byte_start:byte_start + 8]
            if len(byte_bits) < 8:
                break

            byte_val = 0
            for b in byte_bits:
                byte_val = (byte_val << 1) | int(b)

            if byte_val == 0:
                break

            if byte_val > 127:
                logger.warning(f"Non-ASCII byte {byte_val} — possible corruption")
                return None

            chars.append(chr(byte_val))

        if not chars:
            logger.error("No characters decoded from bit stream.")
            return None

        return ''.join(chars)

    def extract(self, watermarked_path: str, master_path: str) -> Optional[str]:
        try:
            img_w = cv2.imread(watermarked_path)
            img_m = cv2.imread(master_path)

            if img_w is None:
                raise FileNotFoundError(f"Cannot read watermarked image: {watermarked_path}")
            if img_m is None:
                raise FileNotFoundError(f"Cannot read master image: {master_path}")

            if img_w.shape != img_m.shape:
                logger.warning(
                f"Shape mismatch detected: watermarked {img_w.shape} vs master {img_m.shape}. "
                f"Resizing watermarked image to master dimensions for analysis."
                )
                img_w = cv2.resize(
                img_w,
                (img_m.shape[1], img_m.shape[0]),
                interpolation=cv2.INTER_LINEAR
                )
                logger.info(f"Watermarked image resized to {img_w.shape}")

                logger.info(f"Watermarked shape: {img_w.shape}")
                logger.info(f"Master shape:      {img_m.shape}")

            # Check: are the two images actually different?
            pixel_diff = np.abs(img_w.astype(np.float32) - img_m.astype(np.float32))
            logger.info(f"Pixel diff — max: {pixel_diff.max():.4f}, mean: {pixel_diff.mean():.6f}")
            if pixel_diff.max() == 0:
                logger.error("IMAGES ARE IDENTICAL — watermark was never written, or wrong file pair.")
                return None

            y_w = cv2.cvtColor(img_w, cv2.COLOR_BGR2YUV).astype(np.float32)[:, :, 0]
            y_m = cv2.cvtColor(img_m, cv2.COLOR_BGR2YUV).astype(np.float32)[:, :, 0]

            LL_w, _ = pywt.dwt2(y_w, 'haar')
            LL_m, _ = pywt.dwt2(y_m, 'haar')

            # Check: are LL bands different?
            ll_diff = np.abs(LL_w - LL_m)
            logger.info(f"LL diff   — max: {ll_diff.max():.4f}, mean: {ll_diff.mean():.6f}")

            h, w = LL_w.shape
            raw_bits = []
            found_terminator = False
            deltas = []             # collect first 64 deltas for inspection

            for i in range(0, h - self.block_size + 1, self.block_size):
                if found_terminator:
                    break
                for j in range(0, w - self.block_size + 1, self.block_size):

                    _, s_w, _ = np.linalg.svd(
                        LL_w[i:i + self.block_size, j:j + self.block_size],
                        full_matrices=False
                    )
                    _, s_m, _ = np.linalg.svd(
                        LL_m[i:i + self.block_size, j:j + self.block_size],
                        full_matrices=False
                    )

                    delta = s_w[0] - s_m[0]
                    bit = 1 if delta > 0 else 0
                    raw_bits.append(bit)

                    if len(deltas) < 64:
                        deltas.append(round(delta, 4))

                    if len(raw_bits) % 8 == 0:
                        byte_val = 0
                        for b in raw_bits[-8:]:
                            byte_val = (byte_val << 1) | b
                        if byte_val == 0:
                            found_terminator = True
                            break

            # Log the first 64 deltas — should cluster around ±0.15
            logger.info(f"First 64 deltas: {deltas}")
            logger.info(f"Extracted {len(raw_bits)} bits, terminator: {found_terminator}")

            if raw_bits:
                # Log first 64 bits to compare with embedder's _string_to_bits output
                logger.info(f"First 64 bits: {raw_bits[:64]}")

            payload = self._bits_to_string(np.array(raw_bits, dtype=np.uint8))

            if payload is None:
                logger.error("Bit-to-string conversion failed.")
                return None

            logger.info(f"Payload extracted: {len(payload)} chars")
            return payload

        except Exception as e:
            logger.error(f"Extraction pipeline failed: {e}", exc_info=True)
            return None