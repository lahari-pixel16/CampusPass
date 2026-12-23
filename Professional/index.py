"""Vercel entry point for the small, single-campus demonstration."""
import gzip
import json
import os
import tempfile
import secrets
from pathlib import Path
from threading import Lock

from flask import g, request
from vercel.blob.errors import BlobNotFoundError, BlobError
from vercel.blob.sync import get_blob, put_blob, query_blobs
from app import create_app, db
from seed import populate

def signing_key():
    # Create the deployment's own secret inside its private store.
    # No key from the developer machine is used.
    name = "config/session-key"
    try:
        return get_blob(name, access="private").body
    except BlobNotFoundError:
        key = secrets.token_bytes(48)
        try:
            put_blob(name, key, access="private", allow_overwrite=False)
        except BlobError:
            return get_blob(name, access="private").body
        return key


folder = Path(tempfile.mkdtemp())
database = folder / "demo.db"
app = create_app(dict(
    SECRET_KEY=signing_key(),
    SQLALCHEMY_DATABASE_URI="sqlite:///" + database.as_posix(),
    SESSION_COOKIE_SECURE=True,
    PRESENTATION=True, CLOUD_POSTERS=True,
))
app.instance_path = str(folder)
lock = Lock()


@app.before_request
def load_demo():
    if request.endpoint in ("static", "events.welcome") or (
        request.path == "/" and not request.cookies
    ):
        return
    lock.acquire()
    g.locked = True
    db.session.remove()
    db.engine.dispose()
    # Immutable revisions avoid cached reads and conflicting overwrites.
    versions = sorted(item.pathname for item in query_blobs(prefix="revisions/"))
    g.revision = int(versions[-1].split("/")[-1]) if versions else 0
    if versions:
        g.original = gzip.decompress(get_blob(versions[-1], access="private").body)
        database.write_bytes(g.original)
    else:
        database.unlink(missing_ok=True)
        populate(hashes=json.loads(os.getenv("DEMO_HASHES", "{}")))
        g.original = None


@app.after_request
def persist_demo(response):
    if not hasattr(g, "original") or response.status_code >= 500:
        return response
    db.session.remove()
    content = database.read_bytes()
    if content != g.original:
        try:
            put_blob(f"revisions/{g.revision+1:012d}", gzip.compress(content),
                     access="private", allow_overwrite=False)
        except Exception:
            app.logger.exception("Failed to save demo revision")
            return app.response_class("Changes could not be saved. Please retry.", status=409)
    return response


@app.teardown_request
def release_demo(error):
    if g.pop("locked", False):
        db.session.remove()
        lock.release()

