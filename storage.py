"""
File storage. Uploads go to Google Cloud Storage when GCS_BUCKET is configured;
otherwise they save to static/uploads locally (handy for testing on your laptop).

Why GCS? Render's free filesystem is wiped on every deploy, so any images or
decks uploaded through the admin panel would disappear. GCS keeps them permanent.

Returns a public URL you can drop straight into an <img src> or an email link.
"""
import io
import json
import os
import uuid

from flask import current_app
from werkzeug.utils import secure_filename

_gcs_client = None


def _get_client():
    """Lazily build a GCS client from the JSON credentials in the env var."""
    global _gcs_client
    if _gcs_client is not None:
        return _gcs_client
    from google.cloud import storage
    from google.oauth2 import service_account

    creds_json = current_app.config.get("GCS_CREDENTIALS_JSON")
    if creds_json:
        info = json.loads(creds_json)
        creds = service_account.Credentials.from_service_account_info(info)
        _gcs_client = storage.Client(credentials=creds, project=info.get("project_id"))
    else:
        # Falls back to Application Default Credentials if you set those up.
        _gcs_client = storage.Client()
    return _gcs_client


def save_file(file_storage, folder="uploads"):
    """
    Save an uploaded file and return (public_url, original_filename).
    `file_storage` is a Werkzeug FileStorage from request.files.
    """
    original = secure_filename(file_storage.filename) or "file"
    # unique name so uploads never overwrite each other
    unique = f"{folder}/{uuid.uuid4().hex}-{original}"

    bucket_name = current_app.config.get("GCS_BUCKET")

    if bucket_name:
        client = _get_client()
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(unique)
        data = file_storage.read()
        blob.upload_from_string(
            data, content_type=file_storage.mimetype or "application/octet-stream"
        )
        # Uniform bucket-level access should make objects public via the bucket
        # policy (see the setup guide). URL pattern is stable:
        public_url = f"https://storage.googleapis.com/{bucket_name}/{unique}"
        return public_url, original

    # ---- Local fallback ----
    upload_dir = os.path.join(current_app.static_folder, "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    disk_name = unique.replace("/", "_")
    path = os.path.join(upload_dir, disk_name)
    file_storage.save(path)
    return f"/static/uploads/{disk_name}", original


def download_bytes(url):
    """
    Fetch a stored file's bytes so we can attach it to an email.
    Works for both GCS objects and local files.
    """
    bucket_name = current_app.config.get("GCS_BUCKET")
    if bucket_name and url.startswith("https://storage.googleapis.com/"):
        prefix = f"https://storage.googleapis.com/{bucket_name}/"
        blob_name = url[len(prefix):]
        client = _get_client()
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(blob_name)
        return blob.download_as_bytes()

    # local file
    if url.startswith("/static/"):
        rel = url[len("/static/"):]
        path = os.path.join(current_app.static_folder, rel)
        with open(path, "rb") as f:
            return f.read()

    raise ValueError(f"Cannot download file from url: {url}")
