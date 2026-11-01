from datetime import datetime
import hashlib
import io
import os
from pathlib import Path
import time
from typing import Any, Dict, Optional, Tuple, Union
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
import uuid
from PIL import Image
from .models.attachment import AttachmentSource, InMemoryAttachment, MediaMetadata

def format_time_full(timestamp_ms: Optional[int]=None) -> str:
    if timestamp_ms is None:
        timestamp_ms = int(time.time() * 1000)
    dt = datetime.fromtimestamp(timestamp_ms / 1000)
    return dt.strftime('%Y-%m-%d %H:%M:%S')

def generate_zalo_uuid(user_agent: str) -> str:
    ua_hash = hashlib.md5(user_agent.encode('utf-8')).hexdigest()
    return f'{uuid.uuid4()}-{ua_hash}'

def encrypt_pin(pin: str) -> str:
    return hashlib.md5(pin.encode('utf-8')).hexdigest()

def validate_pin(encrypted_pin: str, pin: str) -> bool:
    return hashlib.md5(pin.encode('utf-8')).hexdigest() == encrypted_pin

def hex_to_negative_color(hex_color: str) -> int:
    if not hex_color.startswith('#'):
        hex_color = '#' + hex_color
    hex_val = hex_color[1:]
    if len(hex_val) == 6:
        hex_val = 'FF' + hex_val
    decimal = int(hex_val, 16)
    return decimal - 4294967296 if decimal > 2147483647 else decimal

def negative_color_to_hex(negative_color: int) -> str:
    positive_color = negative_color + 4294967296 if negative_color < 0 else negative_color
    hex_val = f'{positive_color:08x}'
    rgb_hex = hex_val[2:] if len(hex_val) == 8 else hex_val
    return f'#{rgb_hex.upper()}'

def get_client_message_type(msg_type: str) -> int:
    types_map = {'webchat': 1, 'chat.voice': 31, 'chat.photo': 32, 'chat.sticker': 36, 'chat.doodle': 37, 'chat.recommended': 38, 'chat.link': 38, 'chat.video.msg': 44, 'share.file': 46, 'chat.gif': 49, 'chat.location.new': 43}
    return types_map.get(msg_type, 1)

def get_file_extension(filename: str) -> str:
    _, ext = os.path.splitext(filename)
    return ext.lstrip('.').lower()

def get_file_name(filepath: str) -> str:
    return os.path.basename(filepath)

def remove_none_keys(d: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in d.items() if v is not None}
remove_undefined_keys = remove_none_keys

def get_file_bytes(source: AttachmentSource) -> Tuple[bytes, str, int]:
    if isinstance(source, InMemoryAttachment):
        return (source.data, source.filename, len(source.data))
    elif isinstance(source, (str, Path)):
        path = Path(source)
        data = path.read_bytes()
        return (data, path.name, len(data))
    elif isinstance(source, bytes):
        return (source, 'file.bin', len(source))
    else:
        raise ValueError(f'Nguồn tệp không được hỗ trợ: {type(source)}')

def get_file_size(source: AttachmentSource) -> int:
    return get_file_bytes(source)[2]

def get_media_metadata(source: AttachmentSource) -> MediaMetadata:
    data, filename, size = get_file_bytes(source)
    width = 0
    height = 0
    try:
        with Image.open(io.BytesIO(data)) as img:
            width, height = img.size
    except Exception:
        pass
    return MediaMetadata(file_name=filename, total_size=size, width=width, height=height)
get_image_metadata = get_media_metadata

def get_md5_large_file(source: AttachmentSource, chunk_size: int=2097152) -> Dict[str, Any]:
    data, _, total_size = get_file_bytes(source)
    chunks_count = (total_size + chunk_size - 1) // chunk_size if chunk_size > 0 else 1
    file_hash = hashlib.md5(data).hexdigest()
    return {'currentChunk': chunks_count, 'data': file_hash}

def make_url(base_url: str, params: Optional[Dict[str, Any]]=None, api_version: int=685, api_type: int=30) -> str:
    parsed = urlparse(base_url)
    query_dict = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if params:
        for k, v in params.items():
            if v is not None:
                query_dict[str(k)] = str(v)
    if 'zpw_ver' not in query_dict:
        query_dict['zpw_ver'] = str(api_version)
    if 'zpw_type' not in query_dict:
        query_dict['zpw_type'] = str(api_type)
    new_query = urlencode(query_dict)
    return urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment))
