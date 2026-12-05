"""
Rutas de autenticación: registro, login, verificación y reset de contraseña.
"""
import hmac
import secrets
import time

from flask import (
    Blueprint, render_template, redirect, url_for,
    session, flash, request, abort
)
from app.utils.decorators import guest_required, login_required
from app.services.auth_service import (
    register_user, verify_email, login_user,
    request_password_reset, reset_password, AuthError
)
from app.repositories import user_repository as user_repo
from app.services.oauth_service import (
    OAuthError,
    authenticate_or_link,
    build_authorization_url,
    fetch_identity,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
OAUTH_STATE_TTL_SECONDS = 600


def _set_user_session(user):
    language = session.get("language")
    session.clear()
    if language:
        session["language"] = language
    session.permanent = True
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["first_name"] = user["first_name"]


def _oauth_return_url(link_user_id):
    return url_for("profile.me") if link_user_id is not None else url_for("auth.login")


@auth_bp.route("/register", methods=["GET", "POST"])
@guest_required
def register():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        username = request.form.get("username", "").strip()
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        password = request.form.get("password", "")

        # Validaciones básicas de campos obligatorios
        if not all([email, username, first_name, last_name, password]):
            flash("All fields are required.", "error")
            return render_template("auth/register.html")

        try:
            register_user(
                email=email,
                username=username,
                first_name=first_name,
                last_name=last_name,
                password=password,
            )
            flash(
                "Account created! Please check your email (MailHog) to verify your account.",
                "success",
            )
            return redirect(url_for("auth.login"))
        except AuthError as e:
            flash(e.message, "error")

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
@guest_required
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Username and password are required.", "error")
            return render_template("auth/login.html")

        try:
            user = login_user(username, password)

            _set_user_session(user)

            flash(f"Welcome back, {user['first_name']}!", "success")

            # Redirigimos a la página que intentaba visitar o a suggestions
            next_page = request.args.get("next")
            if next_page:
                return redirect(next_page)
            return redirect(url_for("browse.suggestions"))

        except AuthError as e:
            flash(e.message, "error")

    return render_template("auth/login.html")


@auth_bp.route("/42")
def oauth42_start():
    state = secrets.token_urlsafe(32)
    link_user_id = session.get("user_id")
    try:
        authorization_url = build_authorization_url(state)
    except OAuthError as error:
        flash(error.args[0], "error")
        return redirect(_oauth_return_url(link_user_id))

    session["oauth42_state"] = state
    session["oauth42_started_at"] = time.time()
    session["oauth42_link_user_id"] = link_user_id
    return redirect(authorization_url)


@auth_bp.route("/42/callback")
def oauth42_callback():
    expected_state = session.pop("oauth42_state", None)
    started_at = session.pop("oauth42_started_at", None)
    link_user_id = session.pop("oauth42_link_user_id", None)
    supplied_state = request.args.get("state", "")
    if (
        not isinstance(expected_state, str)
        or not supplied_state
        or not hmac.compare_digest(expected_state, supplied_state)
        or not isinstance(started_at, (int, float))
        or time.time() - started_at > OAUTH_STATE_TTL_SECONDS
        or session.get("user_id") != link_user_id
    ):
        abort(400, description="Invalid or expired OAuth state.")

    if request.args.get("error"):
        flash("42 Intra authorization was cancelled or denied.", "error")
        return redirect(_oauth_return_url(link_user_id))

    try:
        identity = fetch_identity(request.args.get("code", ""))
        user = authenticate_or_link(identity, link_user_id)
    except OAuthError as error:
        flash(error.args[0], "error")
        return redirect(_oauth_return_url(link_user_id))

    user_repo.update_last_seen(user["id"])
    if link_user_id is None:
        _set_user_session(user)
        flash(f"Welcome to Matcha, {user['first_name']}!", "success")
        return redirect(url_for("browse.suggestions"))

    flash("42 Intra has been linked to your Matcha account.", "success")
    return redirect(url_for("profile.me"))


@auth_bp.route("/logout")
@login_required
def logout():
    user_id = session.get("user_id")
    if user_id:
        user_repo.set_offline(user_id)
    language = session.get("language")
    session.clear()
    if language:
        session["language"] = language
    flash("You have been logged out.", "success")
    return redirect(url_for("main.index"))


@auth_bp.route("/verify/<token>")
def verify(token):
    try:
        verify_email(token)
        flash("Your email has been verified! You can now log in.", "success")
    except AuthError as e:
        flash(e.message, "error")
    return redirect(url_for("auth.login"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
@guest_required
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        if email:
            request_password_reset(email)
        # Siempre mostramos el mismo mensaje (seguridad)
        flash(
            "If an account with that email exists, a reset link has been sent.",
            "success",
        )
        return redirect(url_for("auth.login"))

    return render_template("auth/forgot_password.html")


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
@guest_required
def reset_password_route(token):
    if request.method == "POST":
        password = request.form.get("password", "")
        password2 = request.form.get("password2", "")

        if password != password2:
            flash("Passwords do not match.", "error")
            return render_template("auth/reset_password.html", token=token)

        try:
            reset_password(token, password)
            flash("Your password has been updated. You can now log in.", "success")
            return redirect(url_for("auth.login"))
        except AuthError as e:
            flash(e.message, "error")

    return render_template("auth/reset_password.html", token=token)
