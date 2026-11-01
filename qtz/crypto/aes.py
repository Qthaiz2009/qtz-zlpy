import base64
import json
from typing import Any, Optional, Union
from urllib.parse import unquote
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from ..exceptions import ZaloCryptoError
ZERO_IV = b'\x00' * 16

def _to_key_bytes(secret_key: Union[str, bytes]) -> bytes:
    if isinstance(secret_key, bytes):
        if len(secret_key) in (16, 24, 32):
            return secret_key
        try:
            decoded = base64.b64decode(secret_key)
            if len(decoded) in (16, 24, 32):
                return decoded
        except Exception:
            pass
        return secret_key[:16].ljust(16, b'\x00')
    try:
        decoded = base64.b64decode(secret_key)
        if len(decoded) in (16, 24, 32):
            return decoded
    except Exception:
        pass
    raw = secret_key.encode('utf-8')
    return raw[:16].ljust(16, b'\x00')

def encode_aes(secret_key: Union[str, bytes], data: Union[str, bytes]) -> Optional[str]:
    if data is None:
        return None
    try:
        key_bytes = _to_key_bytes(secret_key)
        cipher = AES.new(key_bytes, AES.MODE_CBC, ZERO_IV)
        data_bytes = data if isinstance(data, bytes) else data.encode('utf-8')
        padded_data = pad(data_bytes, AES.block_size, style='pkcs7')
        encrypted = cipher.encrypt(padded_data)
        return base64.b64encode(encrypted).decode('utf-8')
    except Exception as exc:
        raise ZaloCryptoError(f'encode_aes thất bại: {exc}') from exc

def decode_aes(secret_key: Union[str, bytes], data: Union[str, bytes]) -> Optional[str]:
    if data is None:
        return None
    try:
        data_str = data.decode('utf-8') if isinstance(data, bytes) else data
        data_clean = unquote(data_str)
        key_bytes = _to_key_bytes(secret_key)
        ciphertext = base64.b64decode(data_clean)
        cipher = AES.new(key_bytes, AES.MODE_CBC, ZERO_IV)
        decrypted_padded = cipher.decrypt(ciphertext)
        decrypted = unpad(decrypted_padded, AES.block_size, style='pkcs7')
        return decrypted.decode('utf-8')
    except Exception as exc:
        raise ZaloCryptoError(f'decode_aes thất bại: {exc}') from exc

def decode_resp_aes(key: Union[str, bytes], data: str) -> str:
    try:
        data_clean = unquote(data)
        key_bytes = key if isinstance(key, bytes) else key.encode('utf-8')
        ciphertext = base64.b64decode(data_clean)
        cipher = AES.new(key_bytes, AES.MODE_CBC, ZERO_IV)
        decrypted_padded = cipher.decrypt(ciphertext)
        decrypted = unpad(decrypted_padded, AES.block_size, style='pkcs7')
        return decrypted.decode('utf-8')
    except Exception as exc:
        raise ZaloCryptoError(f'decode_resp_aes thất bại: {exc}') from exc

def decrypt_resp(key: Union[str, bytes], data: str) -> Any:
    raw = decode_resp_aes(key, data)
    try:
        return json.loads(raw)
    except Exception:
        return raw
aes_encrypt_cbc = encode_aes
aes_decrypt_cbc = decode_aes

class AESCipher:

    def __init__(self, key: Optional[Union[str, bytes]]=None) -> None:
        self.key = key or ''

    def encrypt(self, *args: Any, **kwargs: Any) -> Any:
        if len(args) == 2:
            return encode_aes(args[0], args[1])
        if len(args) == 1:
            data = args[0]
            return encode_aes(self.key, data)
        k = kwargs.get('key', self.key)
        d = kwargs.get('data', '')
        return encode_aes(k, d)

    def decrypt(self, *args: Any, **kwargs: Any) -> Any:
        if len(args) == 2:
            return decode_aes(args[0], args[1])
        if len(args) == 1:
            data = args[0]
            return decode_aes(self.key, data)
        k = kwargs.get('key', self.key)
        d = kwargs.get('data', '')
        return decode_aes(k, d)
