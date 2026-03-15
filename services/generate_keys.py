import os
import logging
import secrets
from datetime import datetime
from Crypto.PublicKey import RSA

logger = logging.getLogger(__name__)

def generate_security_keys():
  priv_path = "./keys/private.pem"
  pub_path = "./keys/public.pem"
  env_path = "./.env"
  
  if not os.path.exists(priv_path):
    _rsa_key_generation(priv_path,pub_path,env_path)
  else:
    logger.info("RSA Keys already exists. Skipping generation.")
  
  if os.path.exists(env_path):
    with open(env_path,"r") as f:
      if "AES_KEY" in f.read():
        return
  
  _aes_key_generation(env_path)


def _rsa_key_generation(priv_path,pub_path,env_path):
  key = RSA.generate(2048)
  with open(priv_path,"wb") as f:
    f.write(key.export_key())
  with open(env_path,"a") as f:
    f.write(f"\nPRIVATE_KEY_PATH={priv_path}")


  with open(pub_path,"wb") as f:
    f.write(key.public_key().export_key())
  with open(env_path,"a") as f:
    f.write(f"\nPUBLIC_KEY_PATH={pub_path}")

  logger.info("RSA Key pair generated successfully.")

def _aes_key_generation(env_path):
  aes_key = secrets.token_hex(16)
  with open(env_path,"a") as f:
    f.write(f"\nAES_KEY={aes_key}")
  logger.info("AES Key generated and appended to .env.")