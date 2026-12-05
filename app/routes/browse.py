from flask import (
    Blueprint, render_template, redirect, url_for, session, flash, abort, request
)
from app.utils.decorators import login_required
from app.services.matching_service import (
    get_suggestions,
    get_map_suggestions,
    get_like_lists,
    like_user,
    unlike_user,
    MatchingError,
    SearchValidationError,
)
from app.services.profile_service import has_matching_location

browse_bp = Blueprint("browse", __name__, url_prefix="/browse")


def _browse_context(endpoint):
    try:
        results = get_suggestions(session["user_id"], request.args)
    except SearchValidationError as error:
        abort(400, description=error.message)

    filters = results["filters"]

    def page_url(page):
        query = {
            key: filters[key]
            for key in ("min_age", "max_age", "min_fame", "max_fame")
            if filters[key] is not None
        }
        if filters["location"]:
            query["location"] = filters["location"]
        if filters["tags"]:
            query["tags"] = filters["tags_text"]
        query["sort"] = filters["sort"]
        query["page"] = page
        return url_for(endpoint, **query)

    page = results["page"]
    return {
        **results,
        "action_url": url_for(endpoint),
        "previous_url": page_url(page - 1) if page > 1 else None,
        "next_url": page_url(page + 1) if results["has_next"] else None,
    }


@browse_bp.route("/suggestions")
@login_required
def suggestions():
    if not has_matching_location(session["user_id"]):
        flash("Add a city or neighborhood, or use GPS, to browse matches.", "error")
        return redirect(url_for("profile.me"))
    return render_template(
        "browse/suggestions.html",
        **_browse_context("browse.suggestions"),
    )


@browse_bp.route("/like/<int:user_id>", methods=["POST"])
@login_required
def like(user_id):
    if user_id == session["user_id"]:
        abort(400)

    try:
        matched = like_user(session["user_id"], user_id)
    except MatchingError as error:
        flash(error.message, "error")
    else:
        if matched:
            flash("It's a match! You both liked each other.", "success")
        else:
            flash("Like sent!", "success")
    return redirect(url_for("browse.suggestions"))


@browse_bp.route("/unlike/<int:user_id>", methods=["POST"])
@login_required
def unlike(user_id):
    if user_id == session["user_id"]:
        abort(400)

    try:
        unlike_user(session["user_id"], user_id)
    except MatchingError as error:
        flash(error.message, "error")
    else:
        flash("Like removed.", "success")
    return redirect(url_for("browse.likes"))


@browse_bp.route("/likes")
@login_required
def likes():
    return render_template(
        "browse/likes.html",
        **get_like_lists(session["user_id"]),
    )

@browse_bp.route("/search")
@login_required
def search():
    if not has_matching_location(session["user_id"]):
        flash("Add a city or neighborhood, or use GPS, to search profiles.", "error")
        return redirect(url_for("profile.me"))
    return render_template(
        "browse/search.html",
        **_browse_context("browse.search"),
    )


@browse_bp.route("/map")
@login_required
def map_view():
    if not has_matching_location(session["user_id"]):
        flash("Add a city or neighborhood, or use GPS, to view the map.", "error")
        return redirect(url_for("profile.me"))

    try:
        results = get_map_suggestions(session["user_id"], request.args)
    except SearchValidationError as error:
        abort(400, description=error.message)

    map_points = [
        {
            "first_name": profile["first_name"],
            "city": profile["city"] or "",
            "latitude": profile["map_latitude"],
            "longitude": profile["map_longitude"],
            "profile_url": url_for(
                "profile.view", user_id=profile["user_id"]
            ),
        }
        for profile in results["profiles"]
    ]
    return render_template(
        "browse/map.html",
        map_points=map_points,
        truncated=results["truncated"],
    )
