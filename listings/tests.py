from io import BytesIO
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from uniswap.storage import SupabaseStorage


class SupabaseStorageTests(TestCase):
    def _mock_urlopen(self):
        cm = MagicMock()
        cm.__enter__.return_value = cm
        cm.__exit__.return_value = False
        return cm

    @patch("uniswap.storage.urlopen")
    def test_save_uploads_with_secret_key_and_returns_public_url(self, mock_open):
        mock_open.return_value = self._mock_urlopen()
        storage = SupabaseStorage(
            base_url="https://demo.supabase.co",
            api_key="sb_secret_testkey_12345678",
            bucket="listing-images",
        )
        uploaded = SimpleUploadedFile("my photo.png", b"\x89PNG\r\n", content_type="image/png")

        saved_name = storage.save("listings/my photo.png", uploaded)

        self.assertTrue(saved_name.startswith("listings/my_photo_"))
        self.assertTrue(saved_name.endswith(".png"))
        req = mock_open.call_args[0][0]
        self.assertEqual(req.method, "POST")
        self.assertEqual(
            req.full_url,
            f"https://demo.supabase.co/storage/v1/object/listing-images/{saved_name}",
        )
        self.assertEqual(req.get_header("Apikey"), "sb_secret_testkey_12345678")
        self.assertIsNone(req.get_header("Authorization"))
        self.assertEqual(
            storage.url(saved_name),
            f"https://demo.supabase.co/storage/v1/object/public/listing-images/{saved_name}",
        )

    @patch("uniswap.storage.urlopen")
    def test_legacy_jwt_key_sets_bearer_authorization(self, mock_open):
        mock_open.return_value = self._mock_urlopen()
        storage = SupabaseStorage(
            base_url="https://demo.supabase.co",
            api_key="aaa.bbb.ccc",
            bucket="listing-images",
        )
        storage.save("listings/test.jpg", BytesIO(b"jpegdata"))
        req = mock_open.call_args[0][0]
        self.assertEqual(req.get_header("Authorization"), "Bearer aaa.bbb.ccc")

    @patch("uniswap.storage.urlopen")
    def test_delete_ignores_404(self, mock_open):
        mock_open.side_effect = HTTPError("https://demo.supabase.co", 404, "Not Found", {}, None)
        storage = SupabaseStorage(
            base_url="https://demo.supabase.co",
            api_key="sb_secret_testkey_12345678",
            bucket="listing-images",
        )
        storage.delete("listings/missing.png")
