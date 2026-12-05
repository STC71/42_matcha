from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.services.date_service import (
    DateError,
    get_match,
    get_upcoming_dates,
    propose_date,
    update_date_status,
)
from app.utils.decorators import login_required

dates_bp = Blueprint("dates", __name__, url_prefix="/dates")


@dates_bp.route("/")
@login_required
def index():
    return render_template(
        "dates/index.html",
        dates=get_upcoming_dates(session["user_id"]),
    )


@dates_bp.route("/match/<int:match_id>/propose", methods=["GET", "POST"])
@login_required
def propose(match_id):
    user_id = session["user_id"]
    try:
        match = get_match(user_id, match_id)
    except DateError:
        abort(404)

    if request.method == "POST":
        try:
            propose_date(user_id, match_id, request.form)
        except DateError as error:
            flash(error.message, "error")
        else:
            flash("Date proposal sent.", "success")
            return redirect(url_for("dates.index"))

    zone = ZoneInfo(current_app.config["APP_TIMEZONE"])
    earliest = (datetime.now(zone) + timedelta(hours=1)).replace(second=0, microsecond=0)
    return render_template(
        "dates/propose.html",
        match=match,
        min_scheduled_at=earliest.strftime("%Y-%m-%dT%H:%M"),
        timezone_name=current_app.config["APP_TIMEZONE"],
    )


@dates_bp.route("/<int:date_id>/<action>", methods=["POST"])
@login_required
def update(date_id, action):
    try:
        update_date_status(session["user_id"], date_id, action)
    except DateError as error:
        flash(error.message, "error")
    else:
        status_text = {
            "accept": "accepted",
            "decline": "declined",
            "cancel": "cancelled",
        }[action]
        flash(f"Date proposal {status_text}.", "success")
    return redirect(url_for("dates.index"))
