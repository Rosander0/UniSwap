import mimetypes
import posixpath
import re
import uuid
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


@deconstructible
class SupabaseStorage(Storage):
    """Minimal Django Storage backend for a public Supabase Storage bucket."""

    def __init__(self, base_url=None, api_key=None, bucket=None):
        self.base_url = (base_url or settings.SUPABASE_URL).rstrip("/")
        self.api_key = (api_key or settings.SUPABASE_SECRET_KEY).strip()
        self.bucket = (bucket or settings.SUPABASE_STORAGE_BUCKET).strip()

    def _headers(self, extra=None):
        headers = {"apikey": self.api_key}
        # Legacy JWT service_role keys need Authorization: Bearer; sb_secret_* keys use apikey translation.
        if self.api_key.count(".") == 2:
            headers["Authorization"] = f"Bearer {self.api_key}"
        if extra:
            headers.update(extra)
        return headers

    def _clean_name(self, name):
        return name.replace("\\", "/").lstrip("/")

    def _unique_name(self, name):
        clean = self._clean_name(name)
        folder, filename = posixpath.split(clean)
        stem, ext = posixpath.splitext(filename)
        safe_stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", stem).strip("_")[:60] or "image"
        safe_ext = re.sub(r"[^a-zA-Z0-9.]+", "", ext).lower()[:10]
        unique = f"{safe_stem}_{uuid.uuid4().hex[:8]}{safe_ext}"
        return posixpath.join(folder, unique) if folder else unique

    def _save(self, name, content):
        target = self._unique_name(name)
        if hasattr(content, "seek"):
            content.seek(0)
        data = content.read()
        ctype = (
            getattr(content, "content_type", None)
            or mimetypes.guess_type(target)[0]
            or "application/octet-stream"
        )
        encoded = quote(target, safe="/")
        endpoint = f"{self.base_url}/storage/v1/object/{self.bucket}/{encoded}"
        req = Request(
            endpoint,
            data=data,
            method="POST",
            headers=self._headers({"Content-Type": ctype, "x-upsert": "true"}),
        )
        with urlopen(req, timeout=20):
            pass
        return target

    def delete(self, name):
        if not name:
            return
        encoded = quote(self._clean_name(name), safe="/")
        endpoint = f"{self.base_url}/storage/v1/object/{self.bucket}/{encoded}"
        req = Request(endpoint, method="DELETE", headers=self._headers())
        try:
            with urlopen(req, timeout=15):
                pass
        except HTTPError as exc:
            if exc.code != 404:
                raise

    def exists(self, name):
        # _save always adds a random hex suffix, avoiding an extra network roundtrip.
        return False

    def url(self, name):
        encoded = quote(self._clean_name(name), safe="/")
        return f"{self.base_url}/storage/v1/object/public/{self.bucket}/{encoded}"
