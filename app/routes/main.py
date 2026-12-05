from urllib.parse import urlsplit

from flask import Blueprint, abort, redirect, render_template, request, session, url_for
from app.i18n import LANGUAGES

main_bp = Blueprint("main", __name__)

@main_bp.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("browse.suggestions"))
    return render_template("index.html")


@main_bp.route("/language", methods=["POST"])
def set_language():
    language = request.form.get("language")
    if language not in LANGUAGES:
        abort(400, description="Unsupported language.")

    session["language"] = language
    target = request.form.get("next", "")
    parsed_target = urlsplit(target)
    if (
        target.startswith("/")
        and not target.startswith("//")
        and "\\" not in target
        and not parsed_target.netloc
    ):
        return redirect(target)
    return redirect(url_for("main.index"))
