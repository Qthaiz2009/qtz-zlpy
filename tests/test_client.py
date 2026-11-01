import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
import qtz
from qtz.models.enums import ThreadType

class TestClientExportsAndFactory(unittest.TestCase):

    def test_namespace_exports(self):
        self.assertTrue(hasattr(qtz, 'Client'))
        self.assertTrue(hasattr(qtz, 'Zalo'))
        self.assertTrue(hasattr(qtz, 'SyncZalo'))
        self.assertTrue(hasattr(qtz, 'ZaloAPI'))
        self.assertTrue(hasattr(qtz, 'SyncZaloAPI'))
        self.assertTrue(hasattr(qtz, 'ThreadType'))
        self.assertTrue(hasattr(qtz, 'ReactionType'))
        self.assertTrue(hasattr(qtz, 'Attachment'))
        self.assertTrue(hasattr(qtz, 'AESCipher'))
        self.assertTrue(hasattr(qtz, 'Signer'))

    def test_sync_client_factory(self):
        client = qtz.Client(secret_key='MDEyMzQ1Njc4OWFiY2RlZg==', uid='12345', sync=True)
        self.assertIsInstance(client, qtz.SyncZaloAPI)
        self.assertTrue(hasattr(client, 'send_message'))
        self.assertTrue(hasattr(client, 'sendMessage'))
        self.assertTrue(hasattr(client, 'upload_attachment'))
        self.assertTrue(hasattr(client, 'uploadAttachment'))
        self.assertTrue(hasattr(client, 'messages'))
        self.assertTrue(hasattr(client, 'attachments'))

    def test_async_client_factory(self):
        client = qtz.Client(secret_key='MDEyMzQ1Njc4OWFiY2RlZg==', uid='12345', sync=False)
        self.assertIsInstance(client, qtz.ZaloAPI)
        self.assertTrue(hasattr(client, 'send_message'))
        self.assertTrue(hasattr(client, 'sendMessage'))
        self.assertTrue(hasattr(client, 'upload_attachment'))
        self.assertTrue(hasattr(client, 'uploadAttachment'))
        self.assertTrue(hasattr(client, 'messages'))
        self.assertTrue(hasattr(client, 'attachments'))

    def test_sync_listener_factory(self):
        listener = qtz.Client(sync=True)
        self.assertIsInstance(listener, qtz.SyncZalo)

    def test_async_listener_factory(self):
        listener = qtz.Client(sync=False)
        self.assertIsInstance(listener, qtz.Zalo)

    def test_context_cookie_parsing(self):
        ctx = qtz.ZaloContext(secret_key='MDEyMzQ1Njc4OWFiY2RlZg==', uid='12345')
        ctx.set_cookies_from_string('zpw_sek=abc123; _ga=GA1.2.3')
        self.assertEqual(ctx.cookies['zpw_sek'], 'abc123')
        self.assertEqual(ctx.cookies['_ga'], 'GA1.2.3')
        cookie_str = ctx.get_cookie_string()
        self.assertIn('zpw_sek=abc123', cookie_str)
        self.assertIn('_ga=GA1.2.3', cookie_str)

    def test_sync_api_execution(self):
        client = qtz.Client(secret_key='MDEyMzQ1Njc4OWFiY2RlZg==', uid='12345', sync=True)
        with patch.object(client._async_api.http, 'post', new_callable=AsyncMock) as mock_post, patch.object(client._async_api.http, 'resolve_response', new_callable=AsyncMock) as mock_resolve:
            mock_post.return_value = MagicMock()
            mock_resolve.return_value = {'msgId': '112233'}
            res = client.send_message('Xin chào', thread_id='receiver_123', thread_type=ThreadType.User)
            self.assertEqual(res, {'msgId': '112233'})
            self.assertTrue(mock_post.called)
if __name__ == '__main__':
    unittest.main()
