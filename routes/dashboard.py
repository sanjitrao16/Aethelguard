import os
import uuid
import logging
from flask import Blueprint, render_template, send_file, abort
from flask_login import login_required, current_user
from services.db.db_connect import db
from utils.models import ImageAsset, WatermarkedTransaction
from core.embedder import BifrostEmbedder

logger = logging.getLogger(__name__)
dashboard_bp = Blueprint("dashboard", __name__)
_embedder = BifrostEmbedder(alpha=25.0, block_size=4)


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def index():
    assets = ImageAsset.query.order_by(ImageAsset.upload_date.desc()).all()
    return render_template("dashboard.html", assets=assets)


@dashboard_bp.route("/download/<int:asset_id>")
@login_required
def download(asset_id):
    asset = ImageAsset.query.get_or_404(asset_id)

    # Cache check: same user + same asset -> reuse issued file 
    existing = WatermarkedTransaction.query.filter_by(
        user_id=current_user.id,
        asset_id=asset.id
    ).first()

    if existing and os.path.exists(existing.issued_file_path):
        logger.info(
            f"Cache hit — user={current_user.id} "
            f"asset={asset_id} tracking_id={existing.tracking_id}"
        )
        return send_file(
            existing.issued_file_path,
            as_attachment=True,
            download_name=f"{asset.filename}"
        )

    # Fresh embed
    tracking_id = f"TRK-{uuid.uuid4().hex[:16].upper()}"

    issued_path = _embedder.embed(
        master_path=asset.file_path,
        tracking_id=tracking_id,
        phash=asset.original_phash,
    )

    if not issued_path:
        logger.error(f"Embedding failed — user={current_user.id} asset={asset_id}")
        abort(500)

    tx = WatermarkedTransaction(
        tracking_id=tracking_id,
        user_id=current_user.id,
        asset_id=asset.id,
        issued_file_path=issued_path,
    )
    db.session.add(tx)
    db.session.commit()

    logger.info(
        f"Watermark issued — tracking_id={tracking_id} "
        f"user={current_user.id} asset={asset_id}"
    )

    return send_file(
        issued_path,
        as_attachment=True,
        download_name=f"{asset.filename}"
    )