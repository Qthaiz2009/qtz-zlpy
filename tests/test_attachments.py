import asyncio
import os
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
import qtz
from qtz.models.enums import ThreadType

class TestAttachmentsUpload(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.ctx = qtz.ZaloContext(imei='imei_test_123', secret_key='MDEyMzQ1Njc4OWFiY2RlZg==', uid='user_bot_1')
        self.ctx.id_cloud = 'cloud_target_999'
        self.api = qtz.ZaloAPI(self.ctx)

    async def test_upload_image_direct(self):
        with patch.object(self.api.http, 'post', new_callable=AsyncMock) as mock_post, patch.object(self.api.http, 'resolve_response', new_callable=AsyncMock) as mock_resolve:
            mock_post.return_value = MagicMock()
            mock_resolve.return_value = {'photoId': 'photo_mock_1', 'normalUrl': 'https://zalo.me/normal.png', 'hdUrl': 'https://zalo.me/hd.png', 'finished': 1}
            tmp = os.path.join(tempfile.gettempdir(), 'test_qtz_img.png')
            with open(tmp, 'wb') as f:
                f.write(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4')
            try:
                res = await self.api.upload_attachment(tmp, thread_id='target_u', thread_type=ThreadType.User)
                self.assertEqual(len(res), 1)
                self.assertEqual(res[0]['photoId'], 'photo_mock_1')
                self.assertEqual(res[0]['fileType'], 'image')
                self.assertEqual(res[0]['normalUrl'], 'https://zalo.me/normal.png')
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)

    async def test_upload_file_with_ws_future(self):
        with patch.object(self.api.http, 'post', new_callable=AsyncMock) as mock_post, patch.object(self.api.http, 'resolve_response', new_callable=AsyncMock) as mock_resolve:
            mock_post.return_value = MagicMock()
            mock_resolve.return_value = {'fileId': 'file_ws_123'}
            tmp = os.path.join(tempfile.gettempdir(), 'test_qtz_file.txt')
            with open(tmp, 'wb') as f:
                f.write(b'QTZ test file payload')

            async def trigger_ws():
                while not self.ctx.upload_callbacks.get('file_ws_123'):
                    await asyncio.sleep(0.01)
                fut = self.ctx.upload_callbacks.get('file_ws_123')
                if fut and isinstance(fut, asyncio.Future):
                    fut.set_result({'url': 'https://file.zalo.me/txt', 'checksum': 'abc'})
            try:
                task = asyncio.create_task(trigger_ws())
                res = await self.api.upload_attachment(tmp, thread_id='grp_1', thread_type=ThreadType.Group)
                await task
                self.assertEqual(len(res), 1)
                self.assertEqual(res[0]['fileId'], 'file_ws_123')
                self.assertEqual(res[0]['url'], 'https://file.zalo.me/txt')
                self.assertIn('checksum', res[0])
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)

    async def test_upload_in_memory_attachment(self):
        with patch.object(self.api.http, 'post', new_callable=AsyncMock) as mock_post, patch.object(self.api.http, 'resolve_response', new_callable=AsyncMock) as mock_resolve:
            mock_post.return_value = MagicMock()
            mock_resolve.return_value = {'photoId': 'mem_photo_1', 'finished': 1}
            att = qtz.Attachment.from_bytes(b'image_bytes_here', 'dynamic.png')
            self.assertEqual(att.filename, 'dynamic.png')
            self.assertEqual(att.metadata.total_size, 16)
            res = await self.api.upload_attachment(att, thread_id='u_2', thread_type=ThreadType.User)
            self.assertEqual(len(res), 1)
            self.assertEqual(res[0]['photoId'], 'mem_photo_1')

    async def test_cloud_voice_routing(self):
        with patch.object(self.api.http, 'post', new_callable=AsyncMock) as mock_post, patch.object(self.api.http, 'resolve_response', new_callable=AsyncMock) as mock_resolve:
            mock_post.return_value = MagicMock()
            mock_resolve.return_value = {'fileId': 'voice_ws_456'}
            tmp = os.path.join(tempfile.gettempdir(), 'test_qtz_voice.aac')
            with open(tmp, 'wb') as f:
                f.write(b'fake aac payload')

            async def trigger_ws():
                while not self.ctx.upload_callbacks.get('voice_ws_456'):
                    await asyncio.sleep(0.01)
                fut = self.ctx.upload_callbacks.get('voice_ws_456')
                if fut and isinstance(fut, asyncio.Future):
                    fut.set_result({'voice_url': 'https://voice.zalo.me/audio.aac'})
            try:
                task = asyncio.create_task(trigger_ws())
                res = await self.api.upload_attachment(tmp, thread_id='target_grp', thread_type=ThreadType.Group, config_option={'isCloudVoice': True})
                await task
                self.assertEqual(len(res), 1)
                self.assertEqual(res[0]['fileType'], 'aac')
                url = mock_post.call_args[0][0]
                self.assertIn('/api/message/voice/upload', url)
            finally:
                if os.path.exists(tmp):
                    os.remove(tmp)
if __name__ == '__main__':
    unittest.main()
