from flask import Blueprint, jsonify, session

from app.services.notification_service import get_unread_count
from app.services.chat_service import get_unread_total
from app.utils.decorators import login_required

api_bp = Blueprint("api", __name__)


@api_bp.route("/health")
def health():
    return jsonify(status="ok", service="matcha")


@api_bp.route("/notifications/unread-count")
@login_required
def notifications_unread_count():
    return jsonify(count=get_unread_count(session["user_id"]))


@api_bp.route("/messages/unread-count")
@login_required
def messages_unread_count():
    return jsonify(count=get_unread_total(session["user_id"]))
