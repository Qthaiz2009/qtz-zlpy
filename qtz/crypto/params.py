import base64
import hashlib
import random
from typing import Any, Optional, Tuple
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from ..exceptions import ZaloApiError, ZaloCryptoError
AES_STATIC_KEY = '3FC4F0D2AB50057BCE0D90D9187A22B1'
ZERO_IV = b'\x00' * 16

class ParamsEncryptor:

    def __init__(self, api_type: int, imei: str, first_launch_time: int):
        self.enc_ver: str = 'v2'
        self.zcid: Optional[str] = None
        self.zcid_ext: Optional[str] = None
        self.encrypt_key: Optional[str] = None
        self._create_zcid(api_type, imei, first_launch_time)
        self.zcid_ext = self.random_string(6, 12)
        self._create_encrypt_key()

    def get_encrypt_key(self) -> str:
        if not self.encrypt_key:
            raise ZaloApiError('get_encrypt_key: Chưa tạo encryptKey')
        return self.encrypt_key

    def _create_zcid(self, api_type: int, imei: str, first_launch_time: int) -> None:
        if not api_type or not imei or (not first_launch_time):
            raise ZaloApiError('create_zcid: Thiếu tham số bắt buộc')
        msg = f'{api_type},{imei},{first_launch_time}'
        self.zcid = self.encode_aes(key_str=AES_STATIC_KEY, message=msg, encoder='hex', uppercase=True)

    def _create_encrypt_key(self, attempt: int=0) -> bool:
        if not self.zcid or not self.zcid_ext:
            raise ZaloApiError('create_encrypt_key: zcid hoặc zcid_ext là None')

        def _combine(md5_hex: str, zcid_str: str) -> bool:
            n_even, _ = self.process_str(md5_hex)
            a_even, s_odd = self.process_str(zcid_str)
            if not n_even or not a_even or (not s_odd):
                return False
            s_odd_reversed = list(reversed(s_odd))
            self.encrypt_key = ''.join(n_even[:8]) + ''.join(a_even[:12]) + ''.join(s_odd_reversed[:12])
            return True
        try:
            n_hash = hashlib.md5(self.zcid_ext.encode('utf-8')).hexdigest().upper()
            if _combine(n_hash, self.zcid) or attempt >= 3:
                return True
            return self._create_encrypt_key(attempt + 1)
        except Exception:
            if attempt < 3:
                return self._create_encrypt_key(attempt + 1)
            return False

    def get_params(self) -> Optional[dict[str, str]]:
        if not self.zcid or not self.zcid_ext:
            return None
        return {'zcid': self.zcid, 'zcid_ext': self.zcid_ext, 'enc_ver': self.enc_ver}

    @staticmethod
    def process_str(text: str) -> Tuple[list[str], list[str]]:
        if not text or not isinstance(text, str):
            return ([], [])
        even = [text[i] for i in range(0, len(text), 2)]
        odd = [text[i] for i in range(1, len(text), 2)]
        return (even, odd)

    @staticmethod
    def random_string(min_len: int=6, max_len: int=12) -> str:
        length = random.randint(min_len, max_len)
        chars = '0123456789abcdef'
        return ''.join((random.choice(chars) for _ in range(length)))

    @classmethod
    def encode_aes(cls, key_str: str, message: str, encoder: str='base64', uppercase: bool=False, output_format: Optional[str]=None) -> Optional[str]:
        enc = output_format or encoder
        if not message:
            return None
        try:
            key_bytes = key_str.encode('utf-8')
            cipher = AES.new(key_bytes, AES.MODE_CBC, ZERO_IV)
            padded = pad(message.encode('utf-8'), AES.block_size, style='pkcs7')
            encrypted = cipher.encrypt(padded)
            if enc == 'hex':
                res = encrypted.hex()
                return res.upper() if uppercase else res.lower()
            res = base64.b64encode(encrypted).decode('utf-8')
            return res.upper() if uppercase else res
        except Exception as exc:
            raise ZaloCryptoError(f'ParamsEncryptor.encode_aes thất bại: {exc}') from exc

    @classmethod
    def decode_aes(cls, key_str: str, ciphertext: str, encoder: str='base64', output_format: Optional[str]=None) -> Optional[str]:
        enc = output_format or encoder
        if not ciphertext:
            return None
        try:
            key_bytes = key_str.encode('utf-8')
            if enc == 'hex':
                cipher_bytes = bytes.fromhex(ciphertext)
            else:
                cipher_bytes = base64.b64decode(ciphertext)
            cipher = AES.new(key_bytes, AES.MODE_CBC, ZERO_IV)
            decrypted_padded = cipher.decrypt(cipher_bytes)
            decrypted = unpad(decrypted_padded, AES.block_size, style='pkcs7')
            return decrypted.decode('utf-8')
        except Exception as exc:
            raise ZaloCryptoError(f'ParamsEncryptor.decode_aes thất bại: {exc}') from exc
QTZParamsEncryptor = ParamsEncryptor
