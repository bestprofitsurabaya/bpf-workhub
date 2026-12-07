"""WordPress REST API client for the news scraper.

Provides :class:`WpClient`, a thin wrapper around the WordPress REST API
(application-password auth + nonce-based requests), and :func:`get_wp_session`,
a pre-configured ``requests.Session`` with automatic retries.
"""

from __future__ import annotations

import ipaddress
import logging
import os
import re
import socket
from typing import Any
from urllib.parse import quote, unquote, urlparse

import requests
from requests.adapters import HTTPAdapter
from requests.models import Response
from urllib3.util.retry import Retry

__all__ = ["WpClient", "get_wp_session"]

logger = logging.getLogger(__name__)

MAX_IMAGE_SIZE: int = 10 * 1024 * 1024  # 10 MB hard limit
DOWNLOAD_CHUNK_SIZE: int = 64 * 1024
DEFAULT_TIMEOUT: float = 30.0

# Penghemat kuota hosting: gambar dikompres di sisi scraper sebelum diunggah,
# sehingga varian yang dibuat WordPress juga ikut mengecil.
IMAGE_MAX_WIDTH: int = 1200  # lebar maksimal berkas yang dikirim
IMAGE_JPEG_QUALITY: int = 82
IMAGE_WEBP_QUALITY: int = 80
IMAGE_MIN_SAVING_RATIO: float = 0.10  # pakai hasil optimasi bila >= 10% lebih kecil

try:  # Pillow opsional; tanpa itu upload berjalan seperti biasa.
    from io import BytesIO

    from PIL import Image
except ImportError:  # pragma: no cover
    BytesIO = None  # type: ignore[assignment]
    Image = None  # type: ignore[assignment]


def optimize_image_payload(payload: bytes, content_type: str) -> tuple[bytes, str, str] | None:
    """Kompres ulang ``payload`` gambar agar hemat kuota.

    Mengembalikan ``(payload_baru, content_type_baru, ekstensi_baru)`` atau
    ``None`` bila hasilnya tidak lebih baik (payload asli tetap dipakai).
    """
    if Image is None or not payload:
        return None

    try:
        src = Image.open(BytesIO(payload))
        src.load()
    except Exception:  # noqa: BLE001 - berkas bukan gambar valid
        return None

    try:
        if getattr(src, "is_animated", False):
            return None

        width = src.width or 0
        has_alpha = src.mode in ("RGBA", "LA", "PA") or "transparency" in src.info

        if width > IMAGE_MAX_WIDTH:
            ratio = IMAGE_MAX_WIDTH / float(width)
            src = src.resize(
                (IMAGE_MAX_WIDTH, max(1, int(round(src.height * ratio)))),
                Image.LANCZOS,
            )

        out = BytesIO()
        if has_alpha:
            # Alpha tidak muat di JPEG; WebP menjaga transparansi dan tetap kecil.
            src.save(out, format="WEBP", quality=IMAGE_WEBP_QUALITY, method=6)
            new_type, ext = "image/webp", ".webp"
        else:
            if src.mode not in ("RGB", "L"):
                src = src.convert("RGB")
            src.save(out, format="JPEG", quality=IMAGE_JPEG_QUALITY,
                     optimize=True, progressive=True)
            new_type, ext = "image/jpeg", ".jpg"

        new_payload = out.getvalue()
    except Exception:  # noqa: BLE001 - gagal encode, pakai berkas asli
        logger.warning("Image optimization failed, uploading original", exc_info=True)
        return None
    finally:
        try:
            src.close()
        except Exception:  # noqa: BLE001
            pass

    if len(new_payload) >= len(payload) * (1.0 - IMAGE_MIN_SAVING_RATIO):
        return None

    logger.info(
        "Optimized image %d -> %d bytes (%s)",
        len(payload), len(new_payload), ext,
    )
    return new_payload, new_type, ext


def get_wp_session() -> requests.Session:
    """Return a ``requests.Session`` configured with retries and back-off."""
    session = requests.Session()
    retry = Retry(
        total=3,
        connect=3,
        read=3,
        backoff_factor=0.5,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


class WpClient:
    """Client for a WordPress site's REST API (``/wp-json/wp/v2``)."""

    def __init__(self, wp_url: str, username: str, app_password: str,
                 fallback_auth: tuple[str, str] | None = None) -> None:
        self.wp_url = self._normalize_base_url(wp_url)
        self.username: str = username
        self.app_password: str = app_password
        self.session: requests.Session = get_wp_session()
        self._tag_cache: dict[str, int] = {}
        # Rantai kredensial: application password dulu, lalu (opsional) basic
        # auth username/password biasa — beberapa situs WP memakai plugin
        # JSON Basic Authentication sehingga password biasa diterima REST API.
        self._auth_pairs: list[tuple[str, str]] = [(username, app_password)]
        if fallback_auth and fallback_auth[0] and fallback_auth[1] \
                and tuple(fallback_auth) not in self._auth_pairs:
            self._auth_pairs.append((fallback_auth[0], fallback_auth[1]))
        # Pasangan kredensial yang terbukti berhasil dipakai login();
        # semua request berikutnya otomatis memakainya.
        self.active_auth: tuple[str, str] = self._auth_pairs[0]

    @staticmethod
    def _normalize_base_url(url: str) -> str:
        """Return the WordPress site root from ``url``.

        Accepts either the bare site root (``https://example.com``) or a full
        REST endpoint as stored in ``wp_sites.json``
        (``https://example.com/wp-json/wp/v2/posts``), because appending
        ``/wp-json/wp/v2/...`` to an endpoint that already contains it would
        produce invalid URLs (HTTP 404 ``rest_no_route``).
        """
        base = url.rstrip("/").split("/wp-json")[0]
        if not base:
            raise ValueError(f"Invalid WordPress URL: {url!r}")
        return base

    # ------------------------------------------------------------------ #
    # Authentication
    # ------------------------------------------------------------------ #

    def login(self) -> tuple[bool, str]:
        """Validate credentials against ``/users/me``. Returns ``(ok, message)``.

        Tries each credential pair in order (application password first, then
        the optional basic-auth fallback). The pair that succeeds becomes
        ``active_auth`` for all subsequent requests.
        """
        url = f"{self.wp_url}/wp-json/wp/v2/users/me"
        last_msg = ''
        for auth in self._auth_pairs:
            try:
                resp = self.session.get(url, auth=auth, timeout=DEFAULT_TIMEOUT)
            except requests.RequestException as exc:
                logger.error("Login request failed: %s", exc)
                return False, f"Connection error: {exc}"

            if resp.status_code == 200:
                self.active_auth = auth
                logger.info("Logged in to %s as %s", self.wp_url, auth[0])
                return True, "Login successful"
            last_msg = self._login_error_message(resp)

        logger.error("WP auth failed at %s: %s", self.wp_url, last_msg)
        return False, last_msg

    def _login_error_message(self, resp: Response) -> str:
        """Bangun pesan error actionable dari response login yang gagal."""
        if resp.status_code in (401, 403):
            code = ""
            try:
                code = resp.json().get("code", "")
            except ValueError:
                pass
            if code == "incorrect_password":
                return (
                    f"Password aplikasi salah untuk user '{self.username}'. "
                    "Periksa kembali username & application password di Settings."
                )
            hint = (
                f" Application password & basic auth sudah dicoba untuk user "
                f"'{self.username}'.") if len(self._auth_pairs) > 1 else \
                (
                    f" Application password user '{self.username}' ditolak. "
                    "Buat baru di WP admin: Users → Profile → Application Passwords, "
                    "atau isi basic_username/basic_password di Settings.")
            return (
                f"Kredensial ditolak WordPress (HTTP {resp.status_code}).{hint}"
            )
        return f"Login failed (HTTP {resp.status_code}): {resp.text[:200]}"

    # ------------------------------------------------------------------ #
    # Generic request helper
    # ------------------------------------------------------------------ #

    def request(self, method: str, url: str, nonce: str, **kwargs: Any) -> Response:
        """Perform an authenticated REST request carrying the WP nonce header."""
        headers = kwargs.pop("headers", None) or {}
        headers.setdefault("X-WP-Nonce", nonce)
        kwargs.setdefault("timeout", DEFAULT_TIMEOUT)
        # Pakai pasangan kredensial yang terbukti berhasil di login().
        kwargs.setdefault("auth", self.active_auth)
        return self.session.request(method, url, headers=headers, **kwargs)

    # ------------------------------------------------------------------ #
    # Media
    # ------------------------------------------------------------------ #

    @staticmethod
    def _is_safe_url(url: str) -> bool:
        """SSRF guard: only public http(s) hosts are allowed.

        Resolves every address the hostname maps to and rejects private,
        loopback, link-local, reserved, multicast and unspecified targets.
        (Note: this does not fully protect against DNS-rebinding attacks.)
        """
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        hostname = parsed.hostname
        if not hostname:
            return False
        try:
            addr_infos = socket.getaddrinfo(hostname, None)
        except socket.gaierror as exc:
            logger.warning("Could not resolve host %r: %s", hostname, exc)
            return False
        for info in addr_infos:
            try:
                ip = ipaddress.ip_address(info[4][0])
            except ValueError:
                return False
            if (
                ip.is_private
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_reserved
                or ip.is_multicast
                or ip.is_unspecified
            ):
                logger.warning("Blocked URL pointing at non-public address: %s", url)
                return False
        return True

    # ------------------------------------------------------------------ #
    # Gambar
    # ------------------------------------------------------------------ #

    @staticmethod
    def _image_filename(url: str, content_type: str) -> str:
        """Nama berkas aman untuk media library WordPress.

        Ekstensi diambil dari Content-Type, bukan dari URL: og:image sumber
        kerap berakhiran ``.jfif`` atau mengandung ``%20``, dan WordPress
        menolak ekstensi yang tidak terdaftar pada ``wp_check_filetype``.
        """
        mapping = {
            "image/jpeg": ".jpg",
            "image/jpg": ".jpg",
            "image/pjpeg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp",
            "image/gif": ".gif",
        }
        mime = (content_type or "").split(";")[0].strip().lower()
        ext = mapping.get(mime, ".jpg")

        base = unquote(os.path.basename(urlparse(url).path))
        base = os.path.splitext(base)[0]
        base = re.sub(r"[^A-Za-z0-9._-]+", "-", base).strip("-_.") or "gambar"
        return f"{base[:80]}{ext}"

    @staticmethod
    def _proxy_candidates(url: str):
        """URL asli, lalu versi proxy bila host sumber sudah mati.

        Sejak Des 2026 ``portalnews.newsmaker.id`` tidak bisa di-resolve,
        padahal seluruh og:image artikel menunjuk ke sana. Situs
        ``newsmaker.id`` masih hidup dan image optimizer Next.js-nya mau
        mengambil gambar absolut dari host tersebut untuk domainnya sendiri.
        """
        yield url

        host = (urlparse(url).hostname or "").lower()
        if host == "newsmaker.id" or host.endswith(".newsmaker.id"):
            if "/_next/image" in url:
                return
            yield (
                "https://newsmaker.id/_next/image?url="
                + quote(url, safe="")
                + "&w=1200&q=75"
            )

    def _download_image(self, url: str) -> tuple[bytes, str] | None:
        """Unduh gambar (SSRF + batas 10 MB) -> (payload, content_type)."""
        if not self._is_safe_url(url):
            logger.warning("Refusing unsafe image URL: %s", url)
            return None

        try:
            with self.session.get(url, stream=True, timeout=DEFAULT_TIMEOUT) as resp:
                resp.raise_for_status()
                content_type = resp.headers.get("Content-Type", "image/jpeg")

                if not content_type.lower().startswith("image/"):
                    logger.warning(
                        "Not an image (%s): %s", content_type, url
                    )
                    return None

                length_header = resp.headers.get("Content-Length")
                if length_header and int(length_header) > MAX_IMAGE_SIZE:
                    logger.warning("Image too large (%s bytes): %s", length_header, url)
                    return None

                chunks: list[bytes] = []
                downloaded = 0
                for chunk in resp.iter_content(chunk_size=DOWNLOAD_CHUNK_SIZE):
                    downloaded += len(chunk)
                    if downloaded > MAX_IMAGE_SIZE:
                        logger.warning(
                            "Image exceeds %d byte limit: %s", MAX_IMAGE_SIZE, url
                        )
                        return None
                    chunks.append(chunk)
        except (requests.RequestException, ValueError) as exc:
            logger.error("Failed to download image %s: %s", url, exc)
            return None

        payload = b"".join(chunks)
        if not payload:
            logger.warning("Empty image body: %s", url)
            return None
        return payload, content_type

    def upload_image(self, url: str, nonce: str) -> dict[str, Any] | None:
        """Unduh gambar lalu unggah ke media library WordPress.

        Mencoba URL asli lebih dulu, lalu proxy newsmaker.id bila hostnya
        mati. Berkas dikompres (lihat :func:`optimize_image_payload`) supaya
        semua varian WordPress ikut kecil. Mengembalikan dict attachment WP,
        atau ``None`` bila semua percobaan gagal.
        """
        for candidate in self._proxy_candidates(url):
            downloaded = self._download_image(candidate)
            if not downloaded:
                continue

            payload, content_type = downloaded
            filename = self._image_filename(url, content_type)

            optimized = optimize_image_payload(payload, content_type)
            if optimized:
                payload, content_type, ext = optimized
                filename = f"{os.path.splitext(filename)[0]}{ext}"

            files = {"file": (filename, payload, content_type)}
            resp = self.request(
                "POST",
                f"{self.wp_url}/wp-json/wp/v2/media",
                nonce,
                files=files,
                timeout=120,
            )
            if resp.status_code in (200, 201):
                data: dict[str, Any] = resp.json()
                logger.info(
                    "Uploaded media id=%s from %s (%s)",
                    data.get("id"),
                    url,
                    "proxy" if candidate != url else "langsung",
                )
                return data

            logger.error(
                "Media upload failed (HTTP %d) for %s: %s",
                resp.status_code,
                candidate,
                resp.text[:300],
            )

        return None

    # ------------------------------------------------------------------ #
    # Posts
    # ------------------------------------------------------------------ #

    def create_post(self, data: dict[str, Any], nonce: str, **kwargs: Any) -> Response:
        """Create a new post. ``data`` follows the WP REST post schema."""
        return self.request(
            "POST", f"{self.wp_url}/wp-json/wp/v2/posts", nonce, json=data, **kwargs
        )

    def update_post(self, post_id: int, data: dict[str, Any], nonce: str, **kwargs: Any) -> Response:
        """Update an existing post by ID."""
        return self.request(
            "PUT", f"{self.wp_url}/wp-json/wp/v2/posts/{post_id}", nonce, json=data, **kwargs
        )

    def get_posts(self, nonce: str, params: dict[str, Any] | None = None, **kwargs: Any) -> Response:
        """Fetch posts; ``params`` are passed straight through as query args."""
        return self.request(
            "GET", f"{self.wp_url}/wp-json/wp/v2/posts", nonce, params=params or {}, **kwargs
        )

    def search_posts(self, query: str, nonce: str, **kwargs: Any) -> Response:
        """Search posts by title. Returns a list of matching posts."""
        return self.get_posts(nonce, params={"per_page": 10, "search": query}, **kwargs)

    # ------------------------------------------------------------------ #
    # Tags
    # ------------------------------------------------------------------ #

    def get_or_create_tag(self, name: str, nonce: str) -> int | None:
        """Return the numeric ID of tag ``name``, creating it if missing.

        Results are cached per client instance. Returns ``None`` on failure.
        """
        name = name.strip()
        if not name:
            return None
        if name in self._tag_cache:
            return self._tag_cache[name]

        # 1) Search for an existing tag (case-insensitive match).
        search = self.request(
            "GET",
            f"{self.wp_url}/wp-json/wp/v2/tags",
            nonce,
            params={"search": name, "per_page": 100},
        )
        if search.ok:
            for tag in search.json():
                if str(tag.get("name", "")).lower() == name.lower():
                    tag_id = int(tag["id"])
                    self._tag_cache[name] = tag_id
                    return tag_id

        # 2) Create the tag.
        created = self.request(
            "POST", f"{self.wp_url}/wp-json/wp/v2/tags", nonce, json={"name": name}
        )
        if created.status_code in (200, 201):
            tag_id = int(created.json()["id"])
            self._tag_cache[name] = tag_id
            logger.debug("Created tag %r -> id=%d", name, tag_id)
            return tag_id

        # 3) Handle race condition: WP returns 400 term_exists if another
        #    request created the tag in the meantime.
        try:
            err = created.json()
            if err.get("code") == "term_exists":
                tag_id = int(err["data"]["term_id"])
                self._tag_cache[name] = tag_id
                return tag_id
        except (ValueError, KeyError, TypeError):
            pass

        logger.error(
            "Failed to create tag %r (HTTP %d): %s",
            name,
            created.status_code,
            created.text[:200],
        )
        return None
