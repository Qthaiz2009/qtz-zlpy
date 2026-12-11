import json
import logging
from typing import Any, Callable, Optional, Union
from urllib.parse import urlparse
import httpx
from ..crypto.aes import decode_aes
from ..exceptions import ZaloApiError
logger = logging.getLogger('qtz.transport.http')

class AsyncHttpClient:

    def __init__(self, ctx: Any):
        self.ctx = ctx
        self._client: Optional[httpx.AsyncClient] = None

    def _ensure_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            limits = httpx.Limits(max_keepalive_connections=30, max_connections=100, keepalive_expiry=60.0)
            timeout = httpx.Timeout(self.ctx.options.timeout)
            proxy = self.ctx.options.proxy if self.ctx.options.proxy else None
            cookie_jar = getattr(self.ctx, 'cookie', None)
            kwargs = dict(limits=limits, timeout=timeout, cookies=cookie_jar, verify=True, follow_redirects=True)
            if proxy:
                try:
                    self._client = httpx.AsyncClient(proxy=proxy, **kwargs)
                except TypeError:
                    self._client = httpx.AsyncClient(proxies=proxy, **kwargs)
            else:
                self._client = httpx.AsyncClient(**kwargs)
        return self._client

    def get_default_headers(self, origin: str='https://chat.zalo.me') -> dict[str, str]:
        headers = {'Accept': 'application/json, text/plain, */*', 'Accept-Language': 'vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7', 'Origin': origin, 'Referer': f'{origin}/', 'User-Agent': self.ctx.user_agent or 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36'}
        return headers

    def _update_cookies_from_response(self, response: httpx.Response) -> None:
        for name, value in response.cookies.items():
            self.ctx.set_cookie(name, value)

    async def request(self, url: str, method: str='GET', headers: Optional[dict[str, str]]=None, data: Any=None, json_data: Any=None, files: Any=None, raw: bool=False) -> httpx.Response:
        client = self._ensure_client()
        origin = f'{urlparse(url).scheme}://{urlparse(url).netloc}'
        req_headers = self.get_default_headers(origin) if not raw else {}
        if headers:
            req_headers.update(headers)
        if data is not None and 'Content-Type' not in req_headers and (not files):
            req_headers['Content-Type'] = 'application/x-www-form-urlencoded'
        try:
            resp = await client.request(method=method, url=url, headers=req_headers, data=data, json=json_data, files=files)
            if not raw:
                self._update_cookies_from_response(resp)
            return resp
        except httpx.HTTPError as exc:
            raise ZaloApiError(f'HTTP request thất bại tới {url}: {exc}') from exc

    async def get(self, url: str, headers: Optional[dict[str, str]]=None, raw: bool=False) -> httpx.Response:
        return await self.request(url, method='GET', headers=headers, raw=raw)

    async def post(self, url: str, data: Any=None, json_data: Any=None, files: Any=None, headers: Optional[dict[str, str]]=None, raw: bool=False) -> httpx.Response:
        return await self.request(url, method='POST', headers=headers, data=data, json_data=json_data, files=files, raw=raw)

    async def resolve_response(self, response: httpx.Response, callback: Optional[Callable[[Any], Any]]=None, is_encrypted: bool=True) -> Any:
        if not response.is_success:
            raise ZaloApiError(f'Yêu cầu thất bại với status code {response.status_code}')
        try:
            json_body = response.json()
        except Exception as exc:
            raise ZaloApiError(f'Không thể parse JSON từ phản hồi: {exc}') from exc
        err_code = json_body.get('error_code', 0)
        if err_code != 0:
            err_msg = json_body.get('error_message', 'Lỗi Zalo API không xác định')
            raise ZaloApiError(err_msg, err_code)
        if is_encrypted:
            if not self.ctx.secret_key:
                raise ZaloApiError('Không có secret_key để giải mã dữ liệu phản hồi')
            raw_data = json_body.get('data')
            if raw_data is None:
                decoded_data = json_body
            else:
                decrypted_str = decode_aes(self.ctx.secret_key, raw_data)
                if not decrypted_str:
                    raise ZaloApiError('Giải mã AES phản hồi từ Zalo thất bại')
                try:
                    decoded_data = json.loads(decrypted_str)
                except Exception as exc:
                    raise ZaloApiError(f'Dữ liệu sau giải mã AES không phải JSON hợp lệ: {exc}') from exc
        else:
            decoded_data = json_body
        if isinstance(decoded_data, dict):
            inner_code = decoded_data.get('error_code', 0)
            if inner_code != 0:
                inner_msg = decoded_data.get('error_message', 'Lỗi nghiệp vụ Zalo API')
                raise ZaloApiError(inner_msg, inner_code)
            final_data = decoded_data.get('data', decoded_data)
        else:
            final_data = decoded_data
        if callback is not None:
            return callback(final_data)
        return final_data

    async def aclose(self) -> None:
        if self._client is not None and (not self._client.is_closed):
            await self._client.aclose()

    async def close(self) -> None:
        await self.aclose()
QTZHttpClient = AsyncHttpClient
AsyncHttpTransport = AsyncHttpClient
