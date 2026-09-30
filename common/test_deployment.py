import tempfile
from pathlib import Path
from unittest.mock import patch
from django.test import SimpleTestCase, override_settings
from django.core.files.base import ContentFile
from django.core.exceptions import ImproperlyConfigured
from django.core.files.storage import default_storage
from common.storage import nft_storage, MountedStorage


class StorageDeploymentTests(SimpleTestCase):
    def test_nft_and_general_media_are_separate(self):
        with tempfile.TemporaryDirectory() as folder:
            general = Path(folder) / 'general'
            nft = Path(folder) / 'collectibles'
            with override_settings(MEDIA_ROOT=general, NFT_MEDIA_ROOT=nft, NFT_MEDIA_URL='/nft-media/'):
                name = nft_storage().save('nft/example.png', ContentFile(b'fixture'))
                self.assertTrue((nft / name).exists())
                self.assertFalse((general / name).exists())
                self.assertEqual(nft_storage().url(name), '/nft-media/nft/example.png')
                ordinary = default_storage.save('events/example.png', ContentFile(b'fixture'))
                self.assertTrue((general / ordinary).exists())

    def test_missing_mount_rejects_write(self):
        with tempfile.TemporaryDirectory() as folder:
            storage = MountedStorage(location=folder, mount_path=folder)
            with patch('common.storage.os.path.ismount', return_value=False):
                with self.assertRaises(ImproperlyConfigured):
                    storage.save('nft/test.png', ContentFile(b'fixture'))
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_storage_outside_mount_rejects_write(self):
        with tempfile.TemporaryDirectory() as folder:
            storage = MountedStorage(location=Path(folder) / 'outside', mount_path=Path(folder) / 'mount')
            with patch('common.storage.os.path.ismount', return_value=True):
                with self.assertRaises(ImproperlyConfigured):
                    storage.save('test.png', ContentFile(b'fixture'))

    def test_development_keeps_existing_relative_paths(self):
        with tempfile.TemporaryDirectory() as folder, override_settings(MEDIA_ROOT=folder, NFT_MEDIA_ROOT=None, NFT_MEDIA_URL='/media/'):
            name = nft_storage().save('nft/old.png', ContentFile(b'fixture'))
            self.assertTrue((Path(folder) / name).exists())
            self.assertEqual(nft_storage().url(name), '/media/nft/old.png')
