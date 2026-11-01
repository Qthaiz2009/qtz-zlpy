import base64
import json
from typing import Any, Optional
from urllib.parse import unquote
import zlib
from Crypto.Cipher import AES
from ..exceptions import ZaloApiError, ZaloCryptoError

def decompress_buffer(data: bytes) -> bytes:
    try:
        return zlib.decompress(data)
    except zlib.error:
        try:
            return zlib.decompress(data, -15)
        except zlib.error:
            return zlib.decompress(data, 15 + 32)

def decode_event_data(parsed: dict[str, Any], cipher_key: Optional[str]=None) -> Any:
    if not isinstance(parsed, dict) or 'data' not in parsed:
        raise ZaloApiError(f'Dữ liệu event không hợp lệ: {parsed}')
    raw_data = parsed['data']
    if not isinstance(raw_data, str):
        raise ZaloApiError(f'Gói tin yêu cầu chuỗi string nhưng nhận {type(raw_data)}')
    encrypt_type = parsed.get('encrypt', 0)
    if not isinstance(encrypt_type, int) or encrypt_type < 0 or encrypt_type > 3:
        raise ZaloApiError(f'Loại mã hoá không hợp lệ: {encrypt_type}')
    if encrypt_type == 0:
        return json.loads(raw_data)
    if encrypt_type == 1:
        decoded_buffer = base64.b64decode(raw_data)
    else:
        decoded_buffer = base64.b64decode(unquote(raw_data))
    decrypted_buffer = decoded_buffer
    if encrypt_type != 1:
        if cipher_key and len(decoded_buffer) >= 48:
            try:
                key_bytes = base64.b64decode(cipher_key)
                iv = decoded_buffer[:16]
                aad = decoded_buffer[16:32]
                data_source = decoded_buffer[32:]
                ciphertext = data_source[:-16]
                tag = data_source[-16:]
                cipher = AES.new(key_bytes, AES.MODE_GCM, nonce=iv)
                cipher.update(aad)
                decrypted_buffer = cipher.decrypt_and_verify(ciphertext, tag)
            except Exception as exc:
                raise ZaloCryptoError(f'Giải mã AES-GCM thất bại: {exc}') from exc
        elif encrypt_type == 2:
            raise ZaloApiError('Thiếu cipher_key hoặc độ dài dữ liệu < 48 byte cho encrypt type 2')
    if encrypt_type == 3:
        decompressed = decrypted_buffer
    else:
        decompressed = decompress_buffer(decrypted_buffer)
    decoded_text = decompressed.decode('utf-8')
    return json.loads(decoded_text)
inflate = decompress_buffer
