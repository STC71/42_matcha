"""
Utilidades para subida segura de imágenes.
"""
import os
import uuid
from pathlib import Path
from werkzeug.utils import secure_filename
from flask import current_app
from PIL import Image

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
MAX_PHOTOS_PER_USER = 5


def allowed_file(filename: str) -> bool:
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def generate_unique_filename(original_name: str) -> str:
    """Genera un nombre aleatorio manteniendo la extensión."""
    ext = original_name.rsplit(".", 1)[1].lower() if "." in original_name else "jpg"
    return f"{uuid.uuid4().hex}.{ext}"


def save_image(file_storage, user_id: int) -> tuple[str, str]:
    """
    Guarda una imagen de forma segura.
    Devuelve (filename, original_name).
    """
    if not file_storage or not file_storage.filename:
        raise ValueError("No file provided.")

    original = secure_filename(file_storage.filename)
    if not allowed_file(original):
        raise ValueError("File type not allowed. Use PNG, JPG, JPEG, GIF or WEBP.")

    # Comprobamos tamaño (Flask ya limita MAX_CONTENT_LENGTH, pero por si acaso)
    file_storage.seek(0, os.SEEK_END)
    size = file_storage.tell()
    file_storage.seek(0)
    if size > current_app.config["MAX_CONTENT_LENGTH"]:
        raise ValueError("File too large.")

    # Validamos que realmente sea una imagen
    try:
        img = Image.open(file_storage)
        img.verify()
        file_storage.seek(0)
        img = Image.open(file_storage)
        img.load()
    except Exception:
        raise ValueError("Invalid or corrupted image file.")

    filename = generate_unique_filename(original)
    upload_dir = Path(current_app.config["UPLOAD_FOLDER"]) / str(user_id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    filepath = upload_dir / filename
    file_storage.seek(0)
    img.save(filepath)

    return filename, original
