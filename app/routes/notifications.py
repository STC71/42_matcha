from flask import Blueprint, abort, flash, redirect, render_template, session, url_for

from app.services import notification_service
from app.services.chat_service import ChatError, get_conversation
from app.utils.decorators import login_required
from app.i18n import translate

notifications_bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@notifications_bp.route("/")
@login_required
def inbox():
    return render_template(
        "notifications/inbox.html",
        notifications=notification_service.get_notifications(session["user_id"]),
    )


@notifications_bp.route("/read-all", methods=["POST"])
@login_required
def read_all():
    notification_service.mark_all_read(session["user_id"])
    flash(translate("Notifications marked as read."), "success")
    return redirect(url_for("notifications.inbox"))


@notifications_bp.route("/<int:notification_id>/open-message", methods=["POST"])
@login_required
def open_message(notification_id):
    user_id = session["user_id"]
    notification = notification_service.get_notification(user_id, notification_id)
    if not notification or notification["type"] != "message" or not notification["entity_id"]:
        abort(404)

    try:
        get_conversation(user_id, notification["entity_id"])
    except ChatError:
        abort(404)

    notification_service.mark_read(user_id, notification_id)
    return redirect(
        url_for("chat.conversation", conversation_id=notification["entity_id"])
    )
