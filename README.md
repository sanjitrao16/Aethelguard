# AethelGuard Digital Watermarking System

AethelGuard is a cryptographically secured digital watermarking system for image ownership protection and traitor tracing. It embeds an invisible, encrypted watermark into images at the point of distribution — each recipient receives a uniquely marked copy tied to their identity. If a copy is ever leaked, the forensic extractor can analyse the image, verify the watermark's cryptographic signature, and identify exactly which recipient the copy was issued to.
The system is built around two Python engines — **Bifrost** (embedder) and **Heimdall** (extractor/verifier) — exposed through a Flask web application with a user-facing image library and a separate admin forensic portal

---

## Why Digital Watermarking?

Digital media is trivially copyable. Once an image leaves the hands of the owner, controlling how it spreads becomes nearly impossible through access control alone. Digital watermarking addresses this by embedding ownership and traceability information directly into the image content itself — invisible to the human eye but recoverable through forensic analysis.

Its applications have become more critical:

1. Ownership and Copyright Protection
2. Deepfake and AI Content Authentication
3. Forensic Tracking and Leak Prevention
4. Tamper Detection (Fragile Watermarking)
5. ID and Document Security

---

## System Architecture

![System_Architecture](./AethelGuard_System_Architecture.png)

---

## Core Features

- **Invisible watermarking** — Embeds payload in the luminance channel of the image using DWT-SVD; visually imperceptible at the configured embedding strength
- **Cryptographic payload** — Every watermark is AES-256-GCM encrypted and RSA-2048 signed before embedding; the watermark cannot be forged without the private keys
- **Per-recipient unique fingerprinting** — Each user receives a uniquely tracked copy with a UUID-based tracking ID; the same image issued to two users carries two different watermarks
- **Cache-aware distribution** — The same user requesting the same image always receives the same watermarked copy (same tracking ID), ensuring database and file consistency
- **Reference-based extraction** — Heimdall compares the suspected leaked image against the master PNG at the SVD level; the delta between singular values reveals the embedded bits with high precision
- **Forensic reporting** — On successful extraction, Heimdall reports the tracking ID, the recipient username and email, the source asset, and the exact issue timestamp
- **Admin-gated forensic portal** — The extractor is accessible only through a password-protected admin route, separate from the user authentication system
- **Full audit trail** — All watermark issuances are recorded in `watermarked_transactions` with user ID, asset ID, tracking ID, file path, and timestamp

---

## The Two Engines

### 1. Bifrost Engine (Embedder)

Bifrost is the watermark embedding engine. It takes a master PNG image and a payload (tracking ID + perceptual hash), and produces a watermarked PNG that is visually identical to the original.

**Embedding pipeline:**

1. The first step includes creation of the payload which will be watermarked into the image, the payload in this case includes a unique `tracking_id` associated with the user along with the pHash (perceptible hash) of the image.
2. Further on, this payload is firstly encrypted using AES-256-GCM encrypt and then is digitally signed using RSA-2048.
3. In the embedding process, the payload is first converted from strings to raw bits.
4. The input image is then prepared, by extracting the Y (Luminance) Channel followed by performing Digital Wavelets Transformation (DWT) on the Y channel.
5. It is then split into bands (LL,LH,HL,HH), in which the payload is embedding into the LL band, because it is visually imperceptible.
6. The embedding is done using Singular Value Decomposition (SVD) Block Modulation.
7. After embedding, the whole data is then reconstructed back into the image using IDWT reconstruction.
8. Lastly the watermarked image is then stored as a PNG file.

**Key parameters:**

| Parameter        | Value          | Notes                                    |
| ---------------- | -------------- | ---------------------------------------- |
| Wavelet          | Haar (1-level) | Applied to Y channel                     |
| Embedding domain | LL subband     | Lowest-frequency, highest-energy subband |
| Block size       | 4 × 4 pixels   | One bit per block                        |
| Alpha (strength) | 25.0           | Must match exactly in extractor          |
| Colour space     | YCbCr          | Embedding in luminance only              |
| Output format    | PNG            | Lossless — JPEG would destroy the signal |

### 2. Heimdall Engine (Extractor)

Heimdall is the reference-based watermark extractor and cryptographic verifier. It takes a suspected leaked image and the original master PNG, and produces a forensic verdict.

**Extractor Pipeline:**

1. First both the original image and the potential leaked image are loaded via the Web UI.
2. Certain initial checks are carried on the image, like dimesion check and the leaked image is adjusted to the dimensions of the original image.
3. The same process is then carried out just as done in the Embedder. The image is divided into the channels and DWT is then performed which divides into the four subbands.
4. SVD is performed on both the subbands of both the images and is compared. Through this comparison, we retrieve the bits that are embedded into the image.
5. The retrieved bits are then converted back into a text format.
6. Upon conversion, first the signature is verified, to prove the authenticity of the image and then the payload data is decrypted to get the data.
7. The data is then queried to the database to get the relevant details.

**Why reference-based?**

Blind extraction (without the master image) requires guessing the original singular value per block — an unreliable process because the embedding delta (25.0) is small relative to the natural variation between blocks. Reference-based extraction computes the exact delta between the watermarked and original block, giving a clean and unambiguous bit decision.

---

## Web Interface

### User Portal

**Registration (`/register`)**

- Username (3–80 characters), email, and password.

**Login (`/login`)**

- Email + password authentication via `flask-login`
- "Keep me signed in" persistent session option

**Dashboard (`/dashboard`)**

- Displays all available image assets with thumbnails, filenames, and upload dates
- Each image has a Download button
- On download: Bifrost embeds a unique watermark for the current user and serves the file
- Caching: if the same user downloads the same image again, the previously issued file is served — same tracking ID, no re-embedding.

### Admin Forensic Portal

**Admin Login (`/admin/login`)**

- Separate from user authentication — password-only, session-scoped
- Configured via `ADMIN_PASSWORD` environment variable

**Extractor Portal (`/admin/extractor`)**

- Upload interface for two PNG files: the suspected leaked image and the original master
- Asynchronous analysis via `fetch()` — no page reload
- Results rendered inline:
  - `AUTHENTIC` — tracking ID, recipient username/email, source asset, issue timestamp
  - `TAMPERED` — signal found but cryptographic verification failed
  - `NO_SIGNAL` — no watermark detected in the image.

---

## Robustness and threats it detects

### Threat Detection

| Threat                          | Description                                                                         |
| ------------------------------- | ----------------------------------------------------------------------------------- |
| **Insider leak**                | A trusted recipient intentionally shares their copy externally                      |
| **Screenshot / screen capture** | Recipient captures the image via screenshot rather than downloading                 |
| **Copy attack**                 | Attacker transplants a watermark from one image to another to misdirect attribution |
| **Ambiguity / deadlock attack** | Attacker attempts to produce a fake "original" to challenge ownership               |
| **Collusion attack**            | Multiple recipients pool their copies to cancel watermarks or locate embedded bits  |
| **Oracle attack**               | Attacker queries the system repeatedly to reverse-engineer watermark positions      |
| **Forgery**                     | Attacker attempts to embed a fake payload without cryptographic keys                |
| **Tampering**                   | Attacker modifies the watermarked image to destroy or corrupt the signal            |

### Signal-Level Attacks

| Attack                        | Verdict       | Reason                                                          |
| ----------------------------- | ------------- | --------------------------------------------------------------- |
| PNG → PNG (no change)         | ✅ Robust     | Lossless pipeline; delta is exactly ±25.0                       |
| JPEG recompression            | ❌ Not robust | DCT quantization shifts s[0] unpredictably; noise exceeds alpha |
| Hue / saturation change       | ✅ Robust     | Embedding is in Y (luminance) only; hue/saturation are Cb/Cr    |
| Mild brightness shift (±10)   | ✅ Robust     | Uniform Y offset; delta sign preserved                          |
| Heavy brightness shift (±50)  | ⚠️ Marginal   | May flip weak-block deltas near threshold                       |
| Contrast scale (×1.1–1.3)     | ✅ Robust     | Scales s[0] proportionally in both images; delta sign preserved |
| Contrast scale (×2.0+)        | ❌ Not robust | Aggressive scale may flip delta sign on weak blocks             |
| Gaussian noise (σ < 5)        | ✅ Robust     | Averaged over 4×4 block; perturbation small relative to alpha   |
| Gaussian noise (σ > 20)       | ❌ Not robust | Noise magnitude approaches or exceeds alpha                     |
| Gaussian blur (radius 1–2)    | ✅ Robust     | Blur primarily kills HH/HL subbands; LL survives                |
| Histogram equalisation        | ❌ Not robust | Non-linear remap shifts delta unpredictably per block           |
| Cropping / rotation / scaling | ❌ Not robust | Breaks block-to-block spatial correspondence with master        |
| Screenshotting / recapture    | ❌ Not robust | Equivalent to lossy recompression plus noise plus gamma         |

---

## Tech Stack

| Layer                  | Technology                                                |
| ---------------------- | --------------------------------------------------------- |
| **Watermarking**       | Python, NumPy, OpenCV, PyWavelets                         |
| **Cryptography**       | PyCryptodome (AES-256-GCM), `cryptography` (RSA-2048 PSS) |
| **Perceptual hashing** | ImageHash                                                 |
| **Web framework**      | Flask                                                     |
| **Authentication**     | Flask-Login, Werkzeug (password hashing)                  |
| **ORM**                | Flask-SQLAlchemy                                          |
| **Database**           | PostgreSQL                                                |
| **Frontend**           | Plain HTML, CSS, Vanilla JS (no framework)                |
| **Environment**        | python-dotenv                                             |

---

## Project Directory Structure

```bash
AethelGuard/
├── app.py                          # Flask app factory + entry point
├── config.py                       # Flask configuration class
├── requirements.txt
│
├── core/
│   ├── embedder.py                 # BifrostEmbedder — DWT-SVD watermark embedding
│   ├── extractor.py                # HeimdallExtractor — reference-based extraction
│   └── security.py                 # SecurityEngine — AES-GCM + RSA sign/verify
│
├── routes/
│   ├── auth.py                     # /register  /login  /logout
│   ├── dashboard.py                # /dashboard  /download/<id>
│   └── extractor.py                # /admin/login  /admin/extractor  /admin/analyze
│
├── utils/
│   ├── config.py                   # Storage paths, directory config
│   └── models.py                   # SQLAlchemy models (User, ImageAsset, WatermarkedTransaction)
│
├── services/
│   ├── generate_keys.py            # RSA + AES key generation
│   ├── setup.py                    # initialize_system() — startup orchestration
│   └── db/
│       ├── db_connect.py           # SQLAlchemy db instance
│       └── init_db.py              # DB connection check + create_all()
│
├── scripts/
│   ├── seed_assets.py              # Seed image_assets table from storage/images/
│   └── footprint.py                # Utility scripts
│
├── keys/                           # RSA private/public keys (git-ignored)
│
├── storage/
│   ├── images/                     # Master PNG images
│   └── issued_copies/              # Watermarked output files
│
├── static/
│   ├── css/style.css
│   └── js/dashboard.js
│
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── auth/
│   │   ├── login.html
│   │   └── register.html
│   └── admin/
│       ├── login.html
│       └── extractor.html
│
├── tests/
│   ├── test_embedder.py
│   ├── test_extractor.py
│   ├── test_security.py
│   └── unified_test.py
│
└── logs/                           # Runtime logs (git-ignored)
```

---

## Guide on running it locally

### Prerequisites

- Python 3.11+
- PostgreSQL 14+
- `pip`

###

### Step 1 — Clone the repository

```bash
git clone https://github.com/sanjitrao16/aethelguard.git
cd aethelguard
```

### Step 2 — Create and activate a virtual environment

```bash
python -m venv aethelguard

# macOS / Linux
source aethelguard/bin/activate

# Windows
aethelguard\Scripts\activate
```

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

---

### Step 4 — Create the PostgreSQL database

```bash
psql -U postgres
```

```sql
CREATE DATABASE aethelguard;
CREATE USER youruser WITH PASSWORD 'yourpassword';
GRANT ALL PRIVILEGES ON DATABASE aethelguard TO youruser;
\q
```

---

### Step 5 — Configure environment variables

Create a `.env` file in the project root:

The env files should contain the following variables

- DATABASE_URL
- FLASK_SECRET_KEY
- ADMIN_PASSWORD
- AES_KEY

**Note:** The `AES_KEY` is generated automatically the first time you run the application via `python app.py`.

### Step 6 — Run the application

```bash
python app.py
```

### Step 7 — Seed images

Place your master PNG images in `storage/images/`, then run the seed script to register them in the database:

```bash
python -m scripts.seed_assets
```

This will populate the `image_assets` table so they appear in the dashboard.

### Step 8 — Access the application

| URL                                     | Description                                            |
| --------------------------------------- | ------------------------------------------------------ |
| `http://localhost:5000/register`        | Create a user account                                  |
| `http://localhost:5000/login`           | Sign in                                                |
| `http://localhost:5000/dashboard`       | Image library — browse and download watermarked images |
| `http://localhost:5000/admin/login`     | Admin portal login (use `ADMIN_PASSWORD`)              |
| `http://localhost:5000/admin/extractor` | Heimdall forensic extractor                            |
| `http://localhost:5000/health`          | Health check                                           |

### Running Tests

```bash
# Test cryptographic sign/verify/encrypt/decrypt
python -m tests.test_security

# Test the embedding pipeline
python -m tests.test_embedder

# Test the extraction pipeline
python -m tests.test_extractor

```

---

### Important Notes

- **PNG only** — The watermarking pipeline requires lossless PNG throughout. JPEG recompression will destroy the embedded signal. Always keep master images and issued copies as PNG.
- **Alpha must match** — The `alpha` parameter in `BifrostEmbedder` and `HeimdallExtractor` must be identical. Both are set to `25.0` by default.
- **Master image required for extraction** — Heimdall is reference-based and requires the original master PNG alongside the suspected leaked image.

---
