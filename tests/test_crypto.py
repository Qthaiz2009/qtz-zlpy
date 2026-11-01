import hashlib
import json
import unittest
from qtz.crypto.aes import AESCipher, aes_decrypt_cbc, aes_encrypt_cbc
from qtz.crypto.inflate import decode_event_data, inflate
from qtz.crypto.params import ParamsEncryptor
from qtz.crypto.signer import Signer, get_sign_key
from qtz.utils import generate_zalo_uuid

class TestCrypto(unittest.TestCase):

    def test_aes_encrypt_decrypt(self):
        key = '12345678901234567890123456789012'
        plaintext = 'Hello qtz siêu đẹp trai và siêu bá khí!'
        cipher = AESCipher(key)
        encrypted_b64 = cipher.encrypt(plaintext)
        self.assertIsInstance(encrypted_b64, str)
        decrypted = cipher.decrypt(encrypted_b64)
        self.assertEqual(decrypted, plaintext)

    def test_aes_bytes_compatibility(self):
        key = b'12345678901234567890123456789012'
        data = b'Testing binary data in qtz-zlpy'
        enc = aes_encrypt_cbc(key, data)
        dec = aes_decrypt_cbc(key, enc)
        self.assertEqual(dec.encode('utf-8'), data)

    def test_signer(self):
        params = {'imei': 'test-imei-123', 'type': 30, 'client_version': 655}
        sign_key = get_sign_key('getserverinfo', params)
        self.assertIsInstance(sign_key, str)
        self.assertEqual(len(sign_key), 32)
        sign_login = Signer.get_sign_key('getlogininfo', {'ts': 123456789})
        self.assertIsInstance(sign_login, str)
        self.assertEqual(len(sign_login), 32)
        self.assertEqual(Signer.sign('getlogininfo', {'ts': 123456789}), sign_login)

    def test_params_encryptor(self):
        encryptor = ParamsEncryptor(api_type=30, imei='test-imei-qtz', first_launch_time=1700000000000)
        enk = encryptor.get_encrypt_key()
        self.assertIsNotNone(enk)
        self.assertEqual(len(enk), 32)
        p = encryptor.get_params()
        self.assertIn('zcid', p)
        self.assertIn('enc_ver', p)
        data = {'hello': 'world', 'status': 'qtz_active'}
        data_str = json.dumps(data)
        enc = ParamsEncryptor.encode_aes(enk, data_str)
        dec = ParamsEncryptor.decode_aes(enk, enc)
        self.assertEqual(json.loads(dec), data)

    def test_zalo_uuid_generation(self):
        seed = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        uuid1 = generate_zalo_uuid(seed)
        self.assertIn('-', uuid1)
        ua_hash = hashlib.md5(seed.encode('utf-8')).hexdigest()
        self.assertTrue(uuid1.endswith(f'-{ua_hash}'))
if __name__ == '__main__':
    unittest.main()
