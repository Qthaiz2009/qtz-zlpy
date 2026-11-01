import asyncio
from dataclasses import dataclass, field
import time
from typing import Any, Callable, Optional, Union
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from .exceptions import ZaloApiError

@dataclass
class ZaloOptions:
    self_listen: bool = False
    logging: bool = True
    proxy: Optional[str] = None
    timeout: float = 30.0
    check_update: bool = False
    max_workers: int = 16

class UploadCallbacksMap:

    def __init__(self, default_ttl: float=300.0):
        self._callbacks: dict[str, tuple[Union[Callable, asyncio.Future], float]] = {}
        self._default_ttl = default_ttl

    def set(self, key: str, value: Union[Callable, asyncio.Future], ttl: Optional[float]=None) -> None:
        expiry = time.time() + (ttl if ttl is not None else self._default_ttl)
        self._callbacks[str(key)] = (value, expiry)

    def get(self, key: str) -> Optional[Union[Callable, asyncio.Future]]:
        self._cleanup()
        item = self._callbacks.get(str(key))
        return item[0] if item else None

    def pop(self, key: str) -> Optional[Union[Callable, asyncio.Future]]:
        self._cleanup()
        item = self._callbacks.pop(str(key), None)
        return item[0] if item else None

    def delete(self, key: str) -> None:
        self._callbacks.pop(str(key), None)

    def _cleanup(self) -> None:
        now = time.time()
        expired = [k for k, (_, exp) in self._callbacks.items() if exp < now]
        for k in expired:
            self._callbacks.pop(k, None)

@dataclass
class ZaloContext:
    api_type: int = 30
    api_version: int = 685
    imei: Optional[str] = None
    user_agent: Optional[str] = None
    language: str = 'vi'
    secret_key: Optional[str] = None
    uid: Optional[str] = None
    settings: dict[str, Any] = field(default_factory=dict)
    extra_ver: Optional[str] = None
    login_info: dict[str, Any] = field(default_factory=dict)
    options: ZaloOptions = field(default_factory=ZaloOptions)
    cookies: dict[str, str] = field(default_factory=dict)
    upload_callbacks: UploadCallbacksMap = field(default_factory=UploadCallbacksMap)
    _id_cloud: Optional[str] = None

    @property
    def uploadCallbacks(self) -> UploadCallbacksMap:
        return self.upload_callbacks

    @property
    def id_cloud(self) -> Optional[str]:
        if self._id_cloud:
            return self._id_cloud
        if self.login_info and 'send2me_id' in self.login_info:
            return str(self.login_info['send2me_id'])
        return self.uid

    @id_cloud.setter
    def id_cloud(self, value: Optional[str]) -> None:
        self._id_cloud = value

    @property
    def idCloud(self) -> Optional[str]:
        return self.id_cloud

    @idCloud.setter
    def idCloud(self, value: Optional[str]) -> None:
        self.id_cloud = value

    @property
    def is_logged_in(self) -> bool:
        return bool(self.secret_key and self.uid)

    def get_cookie_string(self) -> str:
        return '; '.join((f'{k}={v}' for k, v in self.cookies.items()))

    def set_cookie(self, key: str, value: str) -> None:
        self.cookies[key] = value

    def set_cookies_from_string(self, cookie_str: str) -> None:
        if not cookie_str:
            return
        parts = cookie_str.split(';')
        for part in parts:
            part = part.strip()
            if '=' in part:
                k, v = part.split('=', 1)
                self.cookies[k.strip()] = v.strip()

    def make_url(self, base_url: str, params: Optional[dict[str, Any]]=None, with_api_version: bool=True) -> str:
        parsed = urlparse(base_url)
        query_dict = dict(parse_qsl(parsed.query, keep_blank_values=True))
        if params:
            for k, v in params.items():
                if v is not None:
                    query_dict[str(k)] = str(v)
        if with_api_version:
            if 'zpw_ver' not in query_dict:
                query_dict['zpw_ver'] = str(self.api_version)
            if 'zpw_type' not in query_dict:
                query_dict['zpw_type'] = str(self.api_type)
        new_query = urlencode(query_dict)
        return urlunparse((parsed.scheme, parsed.netloc, parsed.path, parsed.params, new_query, parsed.fragment))

    def validate_session(self) -> None:
        if not self.is_logged_in:
            raise ZaloApiError(f'Phiên Zalo chưa hợp lệ hoặc chưa đăng nhập. Context: {self}')
QTZContext = ZaloContext
Context = ZaloContext
qtz_context = ZaloContext
