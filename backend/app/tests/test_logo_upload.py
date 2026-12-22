from io import BytesIO

from app.tests.conftest import create_admin, get_admin_token

PNG_1PX = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc\x00\x01"
    b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


class TestLogoUpload:
    def test_upload_logo_requires_admin(self, client, db):
        resp = client.post(
            "/api/admin/content/logo",
            files={"file": ("logo.png", BytesIO(PNG_1PX), "image/png")},
        )
        assert resp.status_code == 401

    def test_customer_cannot_upload_logo(self, client, db):
        from app.tests.conftest import create_user, get_customer_token

        create_user(db, mobile="9876543210")
        token = get_customer_token(client, "9876543210")
        resp = client.post(
            "/api/admin/content/logo",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("logo.png", BytesIO(PNG_1PX), "image/png")},
        )
        assert resp.status_code == 401

    def test_upload_logo_rejects_non_image(self, client, db):
        create_admin(db)
        token = get_admin_token(client)
        resp = client.post(
            "/api/admin/content/logo",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("notes.txt", BytesIO(b"not an image"), "text/plain")},
        )
        assert resp.status_code == 400

    def test_upload_logo_rejects_oversized(self, client, db):
        create_admin(db)
        token = get_admin_token(client)
        big = PNG_1PX + b"\x00" * (5 * 1024 * 1024)
        resp = client.post(
            "/api/admin/content/logo",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("logo.png", BytesIO(big), "image/png")},
        )
        assert resp.status_code == 400

    def test_upload_logo_sets_site_logo_url(self, client, db):
        create_admin(db)
        token = get_admin_token(client)
        resp = client.post(
            "/api/admin/content/logo",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": ("logo.png", BytesIO(PNG_1PX), "image/png")},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["content_key"] == "site.logo_url"
        assert body["content_type"] == "image"
        assert body["image_url"]

        listed = client.get(
            "/api/admin/content/", headers={"Authorization": f"Bearer {token}"}
        ).json()
        logo = next(c for c in listed if c["content_key"] == "site.logo_url")
        assert logo["image_url"] == body["image_url"]
