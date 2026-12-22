import os
import uuid

from flask import current_app
from werkzeug.utils import secure_filename

def save_upload(file_storage, allowed_extensions):
    if not file_storage or not file_storage.filename:
        return None
    original = secure_filename(file_storage.filename)
    if "." not in original:
        raise ValueError("The uploaded file must have an extension.")
    extension = original.rsplit(".", 1)[1].lower()
    if extension not in allowed_extensions:
        raise ValueError("That file type is not allowed.")
    header = file_storage.stream.read(16)
    file_storage.stream.seek(0)
    signatures = {
        "png": header.startswith(b"\x89PNG\r\n\x1a\n"),
        "jpg": header.startswith(b"\xff\xd8\xff"),
        "jpeg": header.startswith(b"\xff\xd8\xff"),
        "webp": header.startswith(b"RIFF") and header[8:12] == b"WEBP",
        "pdf": header.startswith(b"%PDF-"),
    }
    if extension in signatures and not signatures[extension]:
        raise ValueError("The uploaded file content does not match its extension.")
    filename = "{}.{}".format(uuid.uuid4().hex, extension)
    file_storage.save(os.path.join(current_app.config["UPLOAD_FOLDER"], filename))
    return filename


def remove_upload(filename):
    if not filename:
        return
    upload_root = os.path.realpath(current_app.config["UPLOAD_FOLDER"])
    target = os.path.realpath(os.path.join(upload_root, filename))
    if os.path.commonpath([upload_root, target]) == upload_root and os.path.isfile(target):
        os.remove(target)
