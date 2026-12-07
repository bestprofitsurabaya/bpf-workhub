"""Tests for the news scraper module.

Validates that WpClient.request() is called with the correct positional
arguments (url, nonce) and that upload_image() receives the nonce parameter.
"""

import json
import os
import tempfile
import threading
from unittest.mock import patch, MagicMock

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_wp_client():
    """Return a WpClient with mocked session so we never hit real WordPress."""
    from modules.news_scraper.wp_client import WpClient
    client = WpClient("https://example.com/wp-json/wp/v2/posts", "user", "pass-1234")
    client.session = MagicMock()
    return client


def _mock_ok_response(json_data=None, status=200):
    """Build a mock requests.Response that returns ok."""
    resp = MagicMock()
    resp.status_code = status
    resp.ok = status in (200, 201)
    resp.json.return_value = json_data or []
    resp.text = json.dumps(json_data or [])
    resp.headers = {}
    return resp


# ---------------------------------------------------------------------------
# WpClient.request() signature tests
# ---------------------------------------------------------------------------

class TestWpClientRequestSignature:
    """Ensure WpClient.request() and helper methods work correctly."""

    def test_request_requires_url_and_nonce(self):
        """request() should fail if url or nonce are missing."""
        from modules.news_scraper.wp_client import WpClient
        client = WpClient("https://example.com/wp-json/wp/v2/posts", "u", "p")
        client.session = MagicMock()

        with pytest.raises(TypeError, match="url"):
            client.request("GET")

        with pytest.raises(TypeError, match="url"):
            client.request("GET", params={"per_page": 1})

    def test_request_passes_url_to_session(self):
        """The url arg should be forwarded to session.request()."""
        client = _make_wp_client()
        client.session.request.return_value = _mock_ok_response()

        client.request("GET", "https://example.com/wp-json/wp/v2/posts", "nonce123",
                       params={"per_page": 5})

        client.session.request.assert_called_once()
        call_args = client.session.request.call_args
        assert call_args[0][0] == "GET"
        assert call_args[0][1] == "https://example.com/wp-json/wp/v2/posts"
        assert call_args[1]["headers"]["X-WP-Nonce"] == "nonce123"
        assert call_args[1]["params"] == {"per_page": 5}

    def test_request_with_post_json(self):
        """POST with JSON body should pass url, nonce, and json kwarg."""
        client = _make_wp_client()
        client.session.request.return_value = _mock_ok_response({"id": 42}, status=201)

        client.request("POST", "https://example.com/wp-json/wp/v2/posts", "tok",
                       json={"title": "Hello"})

        call_args = client.session.request.call_args
        assert call_args[0][0] == "POST"
        assert call_args[1]["json"] == {"title": "Hello"}

    def test_get_posts_uses_helper(self):
        """get_posts() should delegate to request() with correct URL."""
        client = _make_wp_client()
        client.session.request.return_value = _mock_ok_response([{"id": 1}])

        r = client.get_posts("tok", params={"per_page": 5})
        assert r.status_code == 200
        call_args = client.session.request.call_args
        assert "/wp-json/wp/v2/posts" in call_args[0][1]

    def test_create_post_uses_helper(self):
        """create_post() should send POST with JSON body."""
        client = _make_wp_client()
        client.session.request.return_value = _mock_ok_response({"id": 99}, status=201)

        r = client.create_post({"title": "New"}, "tok")
        assert r.status_code == 201
        call_args = client.session.request.call_args
        assert call_args[0][0] == "POST"
        assert call_args[1]["json"] == {"title": "New"}

    def test_update_post_uses_helper(self):
        """update_post() should send POST to posts/<id>."""
        client = _make_wp_client()
        client.session.request.return_value = _mock_ok_response({"id": 42})

        r = client.update_post(42, {"content": "updated"}, "tok")
        assert r.status_code == 200
        call_args = client.session.request.call_args
        assert "/wp-json/wp/v2/posts/42" in call_args[0][1]

    def test_search_posts_uses_helper(self):
        """search_posts() should use get_posts with search param."""
        client = _make_wp_client()
        client.session.request.return_value = _mock_ok_response([{"id": 1, "title": {"rendered": "Test"}}])

        r = client.search_posts("Test", "tok")
        assert r.status_code == 200
        call_args = client.session.request.call_args
        assert call_args[1]["params"]["search"] == "Test"


# ---------------------------------------------------------------------------
# WpClient URL normalization tests
# ---------------------------------------------------------------------------

class TestWpClientUrlNormalization:
    """WpClient must accept both site root and full REST endpoint URLs.

    Regression test: wp_sites.json stores wp_url as the full endpoint
    ('.../wp-json/wp/v2/posts'), but WpClient appends '/wp-json/wp/v2/...'
    again, producing 404 rest_no_route on every request.
    """

    def test_full_endpoint_url_is_normalized(self):
        from modules.news_scraper.wp_client import WpClient
        client = WpClient("https://example.com/wp-json/wp/v2/posts", "u", "p")
        assert client.wp_url == "https://example.com"

    def test_media_endpoint_url_is_normalized(self):
        from modules.news_scraper.wp_client import WpClient
        client = WpClient("https://example.com/wp-json/wp/v2/media", "u", "p")
        assert client.wp_url == "https://example.com"

    def test_bare_root_url_unchanged(self):
        from modules.news_scraper.wp_client import WpClient
        client = WpClient("https://example.com", "u", "p")
        assert client.wp_url == "https://example.com"

    def test_trailing_slash_stripped(self):
        from modules.news_scraper.wp_client import WpClient
        client = WpClient("https://example.com/", "u", "p")
        assert client.wp_url == "https://example.com"

    def test_login_url_wellformed(self):
        """login() must hit the real /users/me route, not a nested one."""
        from modules.news_scraper.wp_client import WpClient
        client = WpClient("https://example.com/wp-json/wp/v2/posts", "u", "p")
        client.session = MagicMock()
        client.session.get.return_value = _mock_ok_response({"id": 1})
        ok, _msg = client.login()
        assert ok is True
        url = client.session.get.call_args[0][0]
        assert url == "https://example.com/wp-json/wp/v2/users/me"
        assert url.count("/wp-json") == 1

    def _login_response(self, status, code):
        resp = MagicMock()
        resp.status_code = status
        resp.json.return_value = {"code": code, "message": "x", "data": {"status": status}}
        resp.text = json.dumps(resp.json.return_value)
        return resp

    def test_login_401_gives_actionable_message(self):
        """A rejected application password should yield an actionable message."""
        from modules.news_scraper.wp_client import WpClient
        client = WpClient("https://example.com", "it_bpf_surabaya", "bad-pass")
        client.session = MagicMock()
        client.session.get.return_value = self._login_response(401, "rest_not_logged_in")
        ok, msg = client.login()
        assert ok is False
        assert "Application Passwords" in msg
        assert "it_bpf_surabaya" in msg

    def test_login_wrong_password_message(self):
        from modules.news_scraper.wp_client import WpClient
        client = WpClient("https://example.com", "user", "salah")
        client.session = MagicMock()
        client.session.get.return_value = self._login_response(401, "incorrect_password")
        ok, msg = client.login()
        assert ok is False
        assert "Password aplikasi salah" in msg


class TestWpClientFallbackAuth:
    """Basic-auth fallback saat application password ditolak (401)."""

    def _client_with_mock(self, responses):
        from modules.news_scraper.wp_client import WpClient
        client = WpClient("https://example.com", "app_user", "bad-app-pass",
                          fallback_auth=("human", "password"))
        client.session = MagicMock()
        client.session.get.side_effect = responses
        return client

    def test_fallback_used_when_app_password_rejected(self):
        resp401 = MagicMock()
        resp401.status_code = 401
        resp401.json.return_value = {"code": "rest_not_logged_in"}
        resp200 = MagicMock()
        resp200.status_code = 200
        client = self._client_with_mock([resp401, resp200])
        ok, _msg = client.login()
        assert ok is True
        # Kredensial kedua yang aktif untuk request berikutnya
        assert client.active_auth == ("human", "password")
        assert client.session.get.call_count == 2

    def test_request_uses_active_auth_after_fallback(self):
        resp401 = MagicMock(); resp401.status_code = 401
        resp401.json.return_value = {"code": "rest_not_logged_in"}
        resp200 = MagicMock(); resp200.status_code = 200
        client = self._client_with_mock([resp401, resp200])
        client.login()
        client.session.request.return_value = _mock_ok_response([])
        client.get_posts("nonce-x")
        call_kwargs = client.session.request.call_args[1]
        assert call_kwargs["auth"] == ("human", "password")

    def test_no_fallback_when_primary_ok(self):
        resp200 = MagicMock(); resp200.status_code = 200
        client = self._client_with_mock([resp200])
        ok, _msg = client.login()
        assert ok is True
        assert client.active_auth == ("app_user", "bad-app-pass")
        assert client.session.get.call_count == 1

    def test_all_pairs_fail_reports_actionable(self):
        resp401 = MagicMock()
        resp401.status_code = 401
        resp401.json.return_value = {"code": "rest_not_logged_in"}
        client = self._client_with_mock([resp401, resp401])
        ok, msg = client.login()
        assert ok is False
        assert "sudah dicoba" in msg

    def test_make_wp_client_reads_basic_credentials(self):
        """_make_wp_client harus meneruskan basic_username/password sebagai fallback."""
        from modules.news_scraper.routes import _make_wp_client
        site = {
            "wp_url": "https://example.com/wp-json/wp/v2/posts",
            "username": "app_user",
            "app_password": "x",
            "basic_username": "human",
            "basic_password": "password",
        }
        client = _make_wp_client(site)
        assert ("human", "password") in client._auth_pairs

    def test_make_wp_client_without_basic_credentials(self):
        from modules.news_scraper.routes import _make_wp_client
        site = {
            "wp_url": "https://example.com/wp-json/wp/v2/posts",
            "username": "app_user",
            "app_password": "x",
        }
        client = _make_wp_client(site)
        assert len(client._auth_pairs) == 1


# ---------------------------------------------------------------------------
# upload_image() tests
# ---------------------------------------------------------------------------

class TestUploadImage:
    """Ensure upload_image() requires a nonce and works correctly."""

    def test_upload_image_requires_nonce(self):
        """upload_image(url) without nonce should raise TypeError."""
        client = _make_wp_client()
        with pytest.raises(TypeError, match="nonce"):
            client.upload_image("https://example.com/image.jpg")

    def test_upload_image_with_nonce_calls_request(self):
        """upload_image(url, nonce) should call request with POST to media endpoint."""
        client = _make_wp_client()
        client.session.get.return_value.__enter__ = MagicMock(return_value=MagicMock(
            status_code=200,
            headers={"Content-Type": "image/jpeg", "Content-Length": "100"},
            raise_for_status=MagicMock(),
            iter_content=MagicMock(return_value=[b"\x89PNG\r\n\x1a\nfake-image-data"]),
        ))
        client.session.get.return_value.__exit__ = MagicMock(return_value=False)
        client.session.request.return_value = _mock_ok_response({"id": 99, "source_url": "https://example.com/wp-content/uploads/img.jpg"}, status=201)

        result = client.upload_image("https://example.com/image.jpg", "my-nonce")

        assert result is not None
        assert result["id"] == 99
        # Verify it called request with POST to media URL
        client.session.request.assert_called_once()
        call_args = client.session.request.call_args
        assert call_args[0][0] == "POST"
        assert "/wp-json/wp/v2/media" in call_args[0][1]


# ---------------------------------------------------------------------------
# Image optimization (hosting quota)
# ---------------------------------------------------------------------------

class TestImageOptimization:
    """optimize_image_payload() must shrink big images and leave small ones alone."""

    @staticmethod
    def _jpeg(width: int, height: int, quality: int = 95) -> bytes:
        from io import BytesIO
        from PIL import Image

        buf = BytesIO()
        Image.new("RGB", (width, height), (123, 45, 200)).save(
            buf, format="JPEG", quality=quality
        )
        return buf.getvalue()

    def test_large_jpeg_is_resized_and_recompressed(self):
        from modules.news_scraper.wp_client import IMAGE_MAX_WIDTH, optimize_image_payload

        original = self._jpeg(2400, 1600)
        result = optimize_image_payload(original, "image/jpeg")

        assert result is not None
        payload, content_type, ext = result
        assert content_type == "image/jpeg"
        assert ext == ".jpg"
        assert len(payload) < len(original)

        from io import BytesIO
        from PIL import Image

        with Image.open(BytesIO(payload)) as out:
            assert out.width <= IMAGE_MAX_WIDTH

    def test_alpha_png_becomes_webp(self):
        from io import BytesIO

        from PIL import Image

        from modules.news_scraper.wp_client import optimize_image_payload

        buf = BytesIO()
        Image.new("RGBA", (1200, 800), (10, 20, 30, 128)).save(buf, format="PNG")
        result = optimize_image_payload(buf.getvalue(), "image/png")

        assert result is not None
        _, content_type, ext = result
        assert content_type == "image/webp"
        assert ext == ".webp"

    def test_already_optimized_image_keeps_original(self):
        """Second pass gains < IMAGE_MIN_SAVING_RATIO, so the original is kept."""
        from modules.news_scraper.wp_client import optimize_image_payload

        first = optimize_image_payload(self._jpeg(2400, 1600), "image/jpeg")
        assert first is not None
        assert optimize_image_payload(first[0], "image/jpeg") is None

    def test_non_image_payload_keeps_original(self):
        from modules.news_scraper.wp_client import optimize_image_payload

        assert optimize_image_payload(b"not an image", "image/jpeg") is None

    def test_upload_image_sends_optimized_payload(self):
        """The file name/type forwarded to WP must follow the optimized image."""
        client = _make_wp_client()
        original = self._jpeg(2400, 1600)
        client.session.get.return_value.__enter__ = MagicMock(return_value=MagicMock(
            status_code=200,
            headers={"Content-Type": "image/jpeg", "Content-Length": str(len(original))},
            raise_for_status=MagicMock(),
            iter_content=MagicMock(return_value=[original]),
        ))
        client.session.get.return_value.__exit__ = MagicMock(return_value=False)
        client.session.request.return_value = _mock_ok_response({"id": 7}, status=201)

        client.upload_image("https://example.com/big-photo.jpg", "nonce")

        files = client.session.request.call_args.kwargs["files"]
        filename, payload, content_type = files["file"]
        assert filename == "big-photo.jpg"
        assert content_type == "image/jpeg"
        assert len(payload) < len(original)

    def test_upload_image_merename_jfif_ke_jpg(self):
        """WordPress menolak ekstensi .jfif — unggah sebagai .jpg.

        Insiden produksi: foto sumber ber-ekstensi .jfif gagal diunggah
        ("not allowed to upload this file type"), sehingga artikel terbit
        tanpa featured image meski kontennya normal.
        """
        client = _make_wp_client()
        # Payload bukan gambar valid → optimizer melewati (pakai berkas asli),
        # sehingga nama berkas asli yang menentukan ekstensi unggahan.
        client.session.get.return_value.__enter__ = MagicMock(return_value=MagicMock(
            status_code=200,
            headers={"Content-Type": "image/jpeg", "Content-Length": "30"},
            raise_for_status=MagicMock(),
            iter_content=MagicMock(return_value=[b"fake-jpeg-payload"]),
        ))
        client.session.get.return_value.__exit__ = MagicMock(return_value=False)
        client.session.request.return_value = _mock_ok_response({"id": 8}, status=201)

        client.upload_image("https://example.com/foto.jfif", "nonce")

        files = client.session.request.call_args.kwargs["files"]
        filename, _, content_type = files["file"]
        assert filename == "foto.jpg"
        assert content_type == "image/jpeg"

    def test_image_filename_dari_content_type_bukan_url(self):
        """Nama berisi %20 / ekstensi aneh dinormalisasi; ekstensi ikut MIME."""
        from modules.news_scraper.wp_client import WpClient

        assert WpClient._image_filename(
            "https://x.test/Foto%20Emas.jfif", "image/jpeg") == "Foto-Emas.jpg"
        assert WpClient._image_filename(
            "https://x.test/foto.jpeg", "image/webp") == "foto.webp"
        assert WpClient._image_filename(
            "https://x.test/", "image/png") == "gambar.png"

    def test_upload_image_mencoba_proxy_bila_host_sumber_mati(self):
        """og:image portalnews NXDOMAIN → coba proxy image optimizer newsmaker."""
        client = _make_wp_client()
        # Percobaan pertama mengembalikan HTML (host mati/redirect); proxy berhasil.
        dead = MagicMock()
        dead.__enter__ = MagicMock(return_value=MagicMock(
            status_code=200,
            headers={"Content-Type": "text/html"},
            raise_for_status=MagicMock(),
            iter_content=MagicMock(return_value=[b"<html>"]),
        ))
        dead.__exit__ = MagicMock(return_value=False)
        alive = MagicMock()
        alive.__enter__ = MagicMock(return_value=MagicMock(
            status_code=200,
            headers={"Content-Type": "image/jpeg", "Content-Length": "12"},
            raise_for_status=MagicMock(),
            iter_content=MagicMock(return_value=[b"fake-jpeg-1"]),
        ))
        alive.__exit__ = MagicMock(return_value=False)
        client.session.get.side_effect = [dead, alive]
        client._is_safe_url = lambda url: True
        client.session.request.return_value = _mock_ok_response({"id": 9}, status=201)

        result = client.upload_image(
            "https://portalnews.newsmaker.id/foto.jfif", "nonce")

        assert result["id"] == 9
        assert client.session.get.call_count == 2
        proxy_url = client.session.get.call_args_list[1].args[0]
        assert proxy_url.startswith("https://newsmaker.id/_next/image?url=")
        files = client.session.request.call_args.kwargs["files"]
        assert files["file"][0] == "foto.jpg"


# ---------------------------------------------------------------------------
# Auto-scrape: gambar & atribusi sumber berita
# ---------------------------------------------------------------------------

class TestAutoScrapeSourceMedia:
    """Setiap artikel otomatis wajib membawa gambar + tautan sumbernya."""

    @staticmethod
    def _client(media=None):
        from unittest.mock import MagicMock

        client = MagicMock()
        client.wp_url = "https://example.com"
        client.upload_image.return_value = media
        return client

    def test_no_image_url_skips_upload(self):
        from scripts.auto_scrape import attach_source_image

        client = self._client()
        mid = attach_source_image(client, "nonce", {"image_url": ""}, "Judul")

        assert mid == 0
        client.upload_image.assert_not_called()

    def test_uploaded_image_becomes_featured_only(self):
        """Gambar sumber hanya jadi featured image, tidak disisipkan ke konten.

        Kalau gambar yang sama juga ditulis sebagai blok di konten, tema yang
        menampilkan featured image (mis. Newsup) akan menampilkan gambar dua
        kali: sekali sebagai hero, sekali lagi di badan artikel.
        """
        from scripts.auto_scrape import attach_source_image

        media = {
            "id": 321,
            "source_url": "https://example.com/wp-content/uploads/foto.jpg",
            "media_details": {"width": 1200, "height": 675},
        }
        client = self._client(media)
        art = {"image_url": "https://sumber.example/news/foto.jpg"}

        mid = attach_source_image(client, "nonce", art, 'Emas "Naik" & Minyak')

        assert mid == 321

        # Alt text dikirim ke WordPress (SEO gambar + aksesibilitas).
        alt_call = client.request.call_args
        assert alt_call.kwargs["json"] == {"alt_text": 'Emas "Naik" & Minyak'}
        assert "321" in alt_call.args[1]

    def test_failed_upload_keeps_article_flow(self):
        from scripts.auto_scrape import attach_source_image

        client = self._client(None)
        mid = attach_source_image(
            client, "nonce", {"image_url": "https://sumber.example/x.jpg"}, "Judul"
        )

        assert mid == 0

    def test_source_backlink_links_to_original(self):
        from scripts.auto_scrape import source_backlink

        html = source_backlink(
            {"link": "https://newsmaker.id/id/news/commodity/emas-turun", "source": "newsmaker"}
        )

        assert "https://newsmaker.id/id/news/commodity/emas-turun" in html
        assert 'rel="nofollow noopener"' in html
        assert "Sumber asli" in html

    def test_source_backlink_without_link_is_empty(self):
        from scripts.auto_scrape import source_backlink

        assert source_backlink({}) == ""


# ---------------------------------------------------------------------------
# Featured image: fallback ke gambar konten (routes upload pipeline)
# ---------------------------------------------------------------------------

class TestUploadFeaturedImageFallback:
    def test_content_first_image_mengambil_src_pertama(self):
        from modules.news_scraper.routes import _content_first_image

        html = '<p>awal</p><img alt="x" src="https://cdn.test/a.jpg"><img src="https://cdn.test/b.jpg">'
        assert _content_first_image({'content': html}) == 'https://cdn.test/a.jpg'
        assert _content_first_image({'content_html': '<img src="/c.jpg">'}) == '/c.jpg'
        assert _content_first_image({}) == ''

    def test_fallback_ke_gambar_konten_bila_image_url_gagal(self):
        from unittest.mock import MagicMock
        from modules.news_scraper.routes import _upload_featured_image

        client = MagicMock()
        client.upload_image.side_effect = [
            None,
            {'id': 77, 'source_url': 'https://wp.test/uploads/b.jpg'},
        ]
        article = {
            'image_url': 'https://portalnews.newsmaker.id/a.jfif',
            'content': '<p><img src="https://cdn.test/b.jpg"></p>',
        }
        mid, wp_url, note = _upload_featured_image(client, article, 'nonce')

        assert mid == 77
        assert wp_url == 'https://wp.test/uploads/b.jpg'
        assert note == 'https://cdn.test/b.jpg'
        assert client.upload_image.call_count == 2


# ---------------------------------------------------------------------------
# Helper functions tests (from routes.py)
# ---------------------------------------------------------------------------

class TestHelpers:
    """Test the internal helper functions in routes.py."""

    def test_load_json_valid(self, tmp_path):
        from modules.news_scraper.routes import _load_json
        p = tmp_path / "test.json"
        p.write_text('{"key": "value"}')
        result = _load_json(str(p), {})
        assert result == {"key": "value"}

    def test_load_json_missing_returns_default(self):
        from modules.news_scraper.routes import _load_json
        result = _load_json("/nonexistent/path.json", {"default": True})
        assert result == {"default": True}

    def test_save_json_creates_file(self, tmp_path):
        from modules.news_scraper.routes import _save_json
        p = str(tmp_path / "out.json")
        _save_json(p, {"hello": "world"})
        with open(p) as f:
            assert json.load(f) == {"hello": "world"}

    def test_sanitize_csv_prefixes_formula(self):
        from modules.news_scraper.routes import _sanitize_csv
        assert _sanitize_csv("=SUM(A1)") == "'=SUM(A1)"
        assert _sanitize_csv("+hello") == "'+hello"
        assert _sanitize_csv("-100") == "'-100"
        assert _sanitize_csv("@test") == "'@test"
        assert _sanitize_csv("normal text") == "normal text"
        assert _sanitize_csv(None) == ""


# ---------------------------------------------------------------------------
# Branch filtering tests (list_wp_sites helper)
# ---------------------------------------------------------------------------

class TestBranchFiltering:
    """Ensure _visible_sites / _site_matches_branch work for branch users."""

    SITES = {
        "BPF Surabaya": {"branch_code": ""},           # no branch_code set
        "BPF Jakarta (HO)": {"branch_code": "JKT"},
        "BPF Bandung": {"branch_code": "BDG"},
    }

    def test_sby_user_sees_surabaya_without_branch_code(self):
        """it_sby must see 'BPF Surabaya' even when branch_code is missing.

        Regression test: 'sby' is not a substring of 'bpf surabaya', so the
        old naive substring fallback returned zero sites.
        """
        from modules.news_scraper.routes import _visible_sites
        result = _visible_sites(self.SITES, "SBY", "it_sby", "it_sby")
        assert list(result.keys()) == ["BPF Surabaya"]

    def test_branch_code_exact_match(self):
        from modules.news_scraper.routes import _visible_sites
        result = _visible_sites(self.SITES, "BDG", "it_bdg", "it_bdg")
        assert list(result.keys()) == ["BPF Bandung"]

    def test_admin_sees_all_sites(self):
        from modules.news_scraper.routes import _visible_sites
        result = _visible_sites(self.SITES, "", "admin", "admin")
        assert len(result) == 3

    def test_hq_sees_all_sites(self):
        from modules.news_scraper.routes import _visible_sites
        result = _visible_sites(self.SITES, "SBY", "it_hu", "it_hu")
        assert len(result) == 3

    def test_unknown_branch_sees_nothing(self):
        from modules.news_scraper.routes import _visible_sites
        result = _visible_sites(self.SITES, "XXX", "it_xxx", "it_xxx")
        assert result == {}

    def test_match_is_case_insensitive(self):
        from modules.news_scraper.routes import _site_matches_branch
        assert _site_matches_branch("BPF Surabaya", "", "sby") is True
        assert _site_matches_branch("BPF Surabaya", "sby", "SBY") is True


# ---------------------------------------------------------------------------
# ScraperEngine helper tests
# ---------------------------------------------------------------------------

class TestRateLimiter:
    def test_allows_within_limit(self):
        from modules.news_scraper.scraper_engine import RateLimiter
        rl = RateLimiter(max_requests=5, window_seconds=60)
        allowed = rl.check("user1")
        assert allowed is True

    def test_blocks_after_limit(self):
        from modules.news_scraper.scraper_engine import RateLimiter
        rl = RateLimiter(max_requests=2, window_seconds=60)
        rl.check("u1")
        rl.check("u1")
        allowed = rl.check("u1")
        assert allowed is False


class TestProgressTracker:
    def test_set_and_get(self):
        from modules.news_scraper.scraper_engine import ProgressTracker
        pt = ProgressTracker()
        pt.set("task-1", {"stage": "scrape", "progress": 50, "message": "halfway"})
        snap = pt.get("task-1")
        assert snap["stage"] == "scrape"
        assert snap["progress"] == 50
        assert snap["message"] == "halfway"

    def test_get_unknown_returns_none(self):
        from modules.news_scraper.scraper_engine import ProgressTracker
        pt = ProgressTracker()
        assert pt.get("nonexistent") is None


# ---------------------------------------------------------------------------
# SEO helper tests
# ---------------------------------------------------------------------------

class TestSeoOptimizer:
    def test_normalize_title(self):
        from modules.news_scraper.seo_optimizer import normalize_title
        assert normalize_title("Harga Emas Naik!") == normalize_title("harga emas naik")
        assert normalize_title("  Spaced  ") == normalize_title("spaced")

    def test_seo_analyze_returns_score(self):
        from modules.news_scraper.seo_optimizer import seo_analyze
        result = seo_analyze("<h1>Test Title</h1><p>Some content</p><p>More text here for analysis</p>", "Test Title")
        assert "seo_score" in result
        assert isinstance(result["seo_score"], (int, float))
        assert 0 <= result["seo_score"] <= 100
        assert "suggestions" in result

    def test_seo_analyze_empty_content(self):
        from modules.news_scraper.seo_optimizer import seo_analyze
        result = seo_analyze("", "")
        assert result["seo_score"] == 0
        assert len(result["suggestions"]) > 0


# ---------------------------------------------------------------------------
# Integration: route-level smoke test with Flask test client
# ---------------------------------------------------------------------------

@pytest.mark.skipif(True, reason='Requires MySQL Docker environment — run in container')
class TestScraperRoutes:
    """Smoke tests using Flask test client with mocked session."""

    @pytest.fixture
    def client(self):
        from app import app
        app.config["TESTING"] = True
        app.config["SESSION_COOKIE_SECURE"] = False
        with app.test_client() as c:
            yield c

    def _login(self, test_client):
        """Set up a session that looks like a logged-in it_sby user."""
        with test_client.session_transaction() as sess:
            sess["user_role"] = "it_sby"
            sess["user_name"] = "it_sby"
            sess["full_name"] = "IT Surabaya"
            sess["branch_code"] = "SBY"
            sess["csrf_token"] = "test-csrf-token"

    def test_list_sites_requires_auth(self, client):
        """Unauthenticated request should return 401."""
        resp = client.get("/api/scraper/sites")
        assert resp.status_code in (401, 302)

    def test_list_sites_ok_when_logged_in(self, client):
        self._login(client)
        resp = client.get("/api/scraper/sites")
        assert resp.status_code == 200
        data = resp.get_json()
        assert isinstance(data, list)

    def test_test_connection_missing_fields(self, client):
        self._login(client)
        resp = client.post("/api/scraper/test-connection",
                           json={"site_name": "nonexistent"},
                           headers={"X-CSRF-Token": "test-csrf-token"})
        assert resp.status_code == 200
        data = resp.get_json()
        assert data["ok"] is False
        assert "tidak ditemukan" in data["message"]

    def test_upload_missing_site(self, client):
        self._login(client)
        resp = client.post("/api/scraper/upload",
                           json={"site_name": "", "articles": []},
                           headers={"X-CSRF-Token": "test-csrf-token"})
        assert resp.status_code == 400

    def test_upload_missing_articles(self, client):
        self._login(client)
        resp = client.post("/api/scraper/upload",
                           json={"site_name": "TestSite", "articles": []},
                           headers={"X-CSRF-Token": "test-csrf-token"})
        assert resp.status_code == 400

    def test_check_scraper_requires_role(self, client):
        """User with wrong role should get 403."""
        with client.session_transaction() as sess:
            sess["user_role"] = "driver"
            sess["user_name"] = "driver1"
        resp = client.post("/api/scraper/check",
                           json={"pages": 1},
                           headers={"X-CSRF-Token": "test-csrf-token"})
        assert resp.status_code == 403
