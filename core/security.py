import os
import logging
import base64
from typing import Optional, Tuple
from Crypto.Cipher import AES
from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA256
from Crypto.Util.Padding import pad,unpad
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

class SecurityEngine:
    def __init__(self):
        load_dotenv()
        self.aes_key = os.getenv('AES_KEY').encode('utf-8')
        self.private_key_path = os.getenv('PRIVATE_KEY_PATH')
        self.public_key_path = os.getenv("PUBLIC_KEY_PATH")
        
        if len(self.aes_key) not in [16, 24, 32]:
            raise ValueError("AES Key must be 16, 24, or 32 bytes long.")

    def encrypt_payload(self, tracking_id: str, phash: str) -> str:
        """Encrypts the identity data using AES-CBC."""
        try:
            raw_data = f"{tracking_id}|{phash}".encode('utf-8')

            cipher = AES.new(self.aes_key, AES.MODE_CBC)
            ct_bytes = cipher.encrypt(pad(raw_data, AES.block_size))

            encrypted_packet = base64.b64encode(cipher.iv + ct_bytes).decode('utf-8')
            return encrypted_packet
        except Exception as e:
            logger.error(f"Encryption Error: {e}")
            raise

    def sign_payload(self, encrypted_packet: str) -> str:
        """Signs the encrypted packet using RSA Private Key."""
        try:
            with open(self.private_key_path, 'rb') as f:
                key = RSA.import_key(f.read())
            
            h = SHA256.new(encrypted_packet.encode('utf-8'))
            signature = pkcs1_15.new(key).sign(h)
            
            return base64.b64encode(signature).decode('utf-8')
        except Exception as e:
            logger.error(f"Signing Error: {e}")
            raise

    def generate_bifrost_package(self, tracking_id: str, phash: str) -> str:
        """The main entry point to get the final string for watermarking."""
        encrypted = self.encrypt_payload(tracking_id, phash)
        print(encrypted,"\n\n\n")
        signature = self.sign_payload(encrypted)
        print(signature,"\n\n\n")
        
        # We use a '.' as a separator for the extractor to split them later
        return f"{encrypted}.{signature}"
    
    # Add this to SecurityEngine class in core/security.py
    def verify_and_decrypt(self, package: str) -> Optional[Tuple[str, str]]:
        """Verifies RSA signature and decrypts AES payload."""
        try:
            encrypted_data, signature = package.split('.')
        
            # 1. Verify RSA Signature
            with open(self.public_key_path, 'rb') as f:
                pub_key = RSA.import_key(f.read())
        
            h = SHA256.new(encrypted_data.encode('utf-8'))
            pkcs1_15.new(pub_key).verify(h, base64.b64decode(signature))
            logger.info("Digital Signature Verified: Authenticity Confirmed.")

            # 2. Decrypt AES Payload
            raw_bytes = base64.b64decode(encrypted_data)
            iv = raw_bytes[:16]
            ciphertext = raw_bytes[16:]
        
            cipher = AES.new(self.aes_key, AES.MODE_CBC, iv)
            decrypted = unpad(cipher.decrypt(ciphertext), AES.block_size).decode('utf-8')
        
            tracking_id, phash = decrypted.split('|')
            return tracking_id, phash

        except Exception as e:
            logger.error(f"Verification/Decryption failed: {e}")
            return None