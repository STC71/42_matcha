"""
Rutas de perfil: ver y editar el propio perfil, gestionar fotos.
"""
import os
from pathlib import Path
from flask import (
    Blueprint, render_template, redirect, url_for,
    session, flash, request, current_app, send_from_directory, abort
)
from app.utils.decorators import login_required
from app.services.profile_service import (
    get_my_profile, update_my_profile, ProfileError
)
from app.repositories import profile_repository as profile_repo
from app.utils.files import save_image, MAX_PHOTOS_PER_USER

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")


@profile_bp.route("/me", methods=["GET", "POST"])
@login_required
def me():
    user_id = session["user_id"]

    if request.method == "POST":
        action = request.form.get("action", "save_profile")

        # ---------- Subir foto ----------
        if action == "upload_photo":
            file = request.files.get("photo")
            try:
                if profile_repo.count_photos(user_id) >= MAX_PHOTOS_PER_USER:
                    raise ValueError(f"Maximum of {MAX_PHOTOS_PER_USER} photos allowed.")
                filename, original = save_image(file, user_id)
                # Si es la primera foto, la marcamos como perfil
                is_first = profile_repo.count_photos(user_id) == 0
                profile_repo.add_photo(
                    user_id=user_id,
                    filename=filename,
                    original_name=original,
                    is_profile=is_first,
                    position=profile_repo.count_photos(user_id),
                )
                flash("Photo uploaded successfully.", "success")
            except ValueError as e:
                flash(str(e), "error")
            except Exception as e:
                flash("Could not upload photo.", "error")
            return redirect(url_for("profile.me"))

        # ---------- Marcar como foto de perfil ----------
        if action == "set_profile_photo":
            photo_id = request.form.get("photo_id", type=int)
            if photo_id:
                profile_repo.set_profile_photo(photo_id, user_id)
                flash("Profile photo updated.", "success")
            return redirect(url_for("profile.me"))

        # ---------- Eliminar foto ----------
        if action == "delete_photo":
            photo_id = request.form.get("photo_id", type=int)
            if photo_id:
                photos = profile_repo.get_photos(user_id)
                photo = next((p for p in photos if p["id"] == photo_id), None)
                if photo:
                    # Borramos el archivo físico
                    path = Path(current_app.config["UPLOAD_FOLDER"]) / str(user_id) / photo["filename"]
                    if path.exists():
                        path.unlink()
                    profile_repo.delete_photo(photo_id, user_id)
                    flash("Photo deleted.", "success")
            return redirect(url_for("profile.me"))

        # ---------- Guardar datos del perfil ----------
        tags_raw = request.form.get("tags", "")
        tag_list = [t.strip() for t in tags_raw.split(",") if t.strip()]
        try:
            is_complete = update_my_profile(user_id, request.form, tag_list)
            if is_complete:
                flash("Profile updated and marked as complete!", "success")
            else:
                flash(
                    "Profile saved. Add gender, bio (≥10 chars) and a profile photo to complete it.",
                    "success",
                )
        except ProfileError as e:
            flash(e.message, "error")
        return redirect(url_for("profile.me"))

    profile = get_my_profile(user_id)
    tags_str = ", ".join(t["name"] for t in profile.get("tags", []))
    return render_template("profile/me.html", profile=profile, tags_str=tags_str)


@profile_bp.route("/uploads/<int:user_id>/<path:filename>")
@login_required
def serve_upload(user_id, filename):
    """Sirve las fotos de forma controlada."""
    directory = Path(current_app.config["UPLOAD_FOLDER"]) / str(user_id)
    if not directory.exists():
        abort(404)
    return send_from_directory(directory, filename)


@profile_bp.route("/<int:user_id>")
@login_required
def view(user_id):
    if user_id == session["user_id"]:
        return redirect(url_for("profile.me"))

    profile = profile_repo.get_profile(user_id)
    if not profile:
        flash("User not found.", "error")
        return redirect(url_for("browse.suggestions"))

    profile["tags"] = profile_repo.get_user_tags(user_id)
    profile["photos"] = profile_repo.get_photos(user_id)
    return render_template("profile/view.html", profile=profile)
