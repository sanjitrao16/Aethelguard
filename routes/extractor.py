import os
import logging
import tempfile
from functools import wraps
from flask import (Blueprint, render_template, request,
                   jsonify, redirect, url_for, flash, session)
from utils.models import WatermarkedTransaction
from core.extractor import HeimdallExtractor
from core.security import SecurityEngine

logger = logging.getLogger(__name__)
extractor_bp = Blueprint("extractor", __name__, url_prefix="/admin")

_extractor = HeimdallExtractor(alpha=25.0, block_size=4)
_security  = SecurityEngine()


def _admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("extractor.admin_login"))
        return f(*args, **kwargs)
    return decorated


# Admin auth
@extractor_bp.route("/login", methods=["GET", "POST"])
def admin_login():
    if session.get("is_admin"):
        return redirect(url_for("extractor.portal"))

    if request.method == "POST":
        from config import FlaskConfig
        if request.form.get("password", "") == FlaskConfig.ADMIN_PASSWORD:
            session["is_admin"] = True
            session.permanent = False
            return redirect(url_for("extractor.portal"))
        flash("Invalid admin password.", "danger")

    return render_template("admin/login.html")


@extractor_bp.route("/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("extractor.admin_login"))


# Portal
@extractor_bp.route("/extractor")
@_admin_required
def portal():
    return render_template("admin/extractor.html")


# Analyze
@extractor_bp.route("/analyze", methods=["POST"])
@_admin_required
def analyze():
    if "leaked" not in request.files or "master" not in request.files:
        return jsonify({"success": False, "error": "Both images are required."}), 400

    leaked_file = request.files["leaked"]
    master_file = request.files["master"]

    for f in (leaked_file, master_file):
        if not f.filename.lower().endswith(".png"):
            return jsonify({"success": False, "error": "Only PNG files are accepted."}), 400

    leaked_path = master_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as lt:
            leaked_path = lt.name
            leaked_file.save(leaked_path)

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as mt:
            master_path = mt.name
            master_file.save(master_path)

        package = _extractor.extract(leaked_path, master_path)

        if not package:
            return jsonify({
                "verdict": "NO_SIGNAL",
                "message": "No watermark signal could be extracted from this image."
            })

        result = _security.verify_and_decrypt(package)

        if not result:
            return jsonify({
                "verdict": "TAMPERED",
                "message": "Signal found but cryptographic verification failed. "
                           "Image may have been tampered with or is not from AethelGuard."
            })

        tracking_id, _ = result
        tx = WatermarkedTransaction.query.filter_by(tracking_id=tracking_id).first()

        if not tx:
            return jsonify({
                "verdict": "AUTHENTIC_UNREGISTERED",
                "tracking_id": tracking_id,
                "message": "Valid watermark found but no matching database record."
            })

        return jsonify({
            "verdict": "AUTHENTIC",
            "tracking_id": tracking_id,
            "issued_to": {
                "username": tx.user.username,
                "email":    tx.user.email,
            },
            "asset": {
                "filename": tx.asset.filename,
                "asset_id": tx.asset.id,
            },
            "issued_at": tx.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC"),
        })

    except Exception as e:
        logger.error(f"Analyze failed: {e}", exc_info=True)
        return jsonify({"verdict": "ERROR", "message": "Internal analysis error."}), 500

    finally:
        for path in filter(None, [leaked_path, master_path]):
            try:
                os.unlink(path)
            except OSError:
                pass