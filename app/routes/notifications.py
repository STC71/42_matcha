from flask import Blueprint, flash, redirect, render_template, session, url_for

from app.services import notification_service
from app.utils.decorators import login_required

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
    flash("Notifications marked as read.", "success")
    return redirect(url_for("notifications.inbox"))
