import asyncio
import base64
import json
import logging
import re
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional
from ..crypto.aes import decrypt_resp
from ..crypto.params import ParamsEncryptor
from ..crypto.signer import get_sign_key
from ..exceptions import ZaloApiError, ZaloApiLoginQRAborted, ZaloApiLoginQRDeclined
from ..models.enums import LoginQRCallbackEventType
logger = logging.getLogger('qtz.apis.auth')

async def get_encrypt_param(ctx: Any, encrypt_params: bool, api_type_name: str) -> Dict[str, Any]:
    params: Dict[str, Any] = {}
    data = {'computer_name': 'Web', 'imei': ctx.imei, 'language': ctx.language, 'ts': int(time.time() * 1000)}
    enk = None
    if encrypt_params:
        encryptor = ParamsEncryptor(api_type=ctx.api_type, imei=data['imei'], first_launch_time=int(time.time() * 1000))
        enk = encryptor.get_encrypt_key()
        stringified_data = json.dumps(data, separators=(',', ':'))
        encoded_data = ParamsEncryptor.encode_aes(enk, stringified_data, output_format='base64', uppercase=False)
        p = encryptor.get_params()
        if p:
            params.update(p)
            params['params'] = encoded_data
    if not enk:
        params.update(data)
    params['type'] = ctx.api_type
    params['client_version'] = ctx.api_version
    if api_type_name == 'getserverinfo':
        sign_params = {'imei': ctx.imei, 'type': ctx.api_type, 'client_version': ctx.api_version, 'computer_name': 'Web'}
    else:
        sign_params = params
    params['signkey'] = get_sign_key(api_type_name, sign_params)
    return {'params': params, 'enk': enk}

async def login(ctx: Any, http: Any, encrypt_params: bool=True) -> Dict[str, Any]:
    if encrypt_params:
        try:
            encrypted_params_bundle = await get_encrypt_param(ctx, True, 'getlogininfo')
            query_params = dict(encrypted_params_bundle['params'])
            query_params['nretry'] = 0
            url = ctx.make_url('https://wpa.chat.zalo.me/api/login/getLoginInfo', query_params)
            resp = await http.get(url)
            if resp.is_success:
                json_body = resp.json()
                enk = encrypted_params_bundle.get('enk')
                raw_data = json_body.get('data')
                if enk and raw_data:
                    decrypted_str = decrypt_resp(enk, raw_data)
                    login_info = json.loads(decrypted_str) if isinstance(decrypted_str, str) else decrypted_str
                    if isinstance(login_info, dict):
                        if login_info.get('error_code') == 0 and login_info.get('data'):
                            return login_info.get('data')
                        if 'zpw_enk' in login_info:
                            return login_info
        except Exception:
            pass
    url = ctx.make_url('https://wpa.chat.zalo.me/api/login/getLoginInfo', {'imei': ctx.imei}, with_api_version=False)
    resp = await http.get(url)
    if not resp.is_success or (resp.json().get('error_code') != 0 if resp.is_success else True):
        url = f'https://wpa.zaloapp.com/api/login/getLoginInfo?imei={ctx.imei}'
        resp = await http.get(url)
        if not resp.is_success:
            raise ZaloApiError(f'Lấy thông tin đăng nhập thất bại: HTTP {resp.status_code}')
    json_body = resp.json()
    if json_body.get('error_code') != 0:
        raise ZaloApiError(f"Đăng nhập thất bại: {json_body.get('error_message')}")
    data = json_body.get('data')
    if not data:
        raise ZaloApiError('Không tìm thấy dữ liệu đăng nhập từ server')
    return data

async def get_server_info(ctx: Any, http: Any, encrypt_params: bool=False) -> Dict[str, Any]:
    encrypted_params_bundle = await get_encrypt_param(ctx, encrypt_params, 'getserverinfo')
    signkey = encrypted_params_bundle['params'].get('signkey')
    if not signkey:
        raise ZaloApiError('Thiếu signkey lấy thông tin server')
    url = ctx.make_url('https://wpa.chat.zalo.me/api/login/getServerInfo', {'imei': ctx.imei, 'type': ctx.api_type, 'client_version': ctx.api_version, 'computer_name': 'Web', 'signkey': signkey}, with_api_version=False)
    resp = await http.get(url)
    if not resp.is_success:
        raise ZaloApiError(f'Lấy Server Info thất bại: HTTP {resp.status_code}')
    json_body = resp.json()
    if json_body.get('data') is None:
        raise ZaloApiError(f"Lỗi Server Info: {json_body.get('error_message')}")
    return json_body['data']

ID_HEADERS = {
    'Accept': 'application/json, text/plain, */*',
    'Origin': 'https://id.zalo.me',
    'Referer': 'https://id.zalo.me/account?continue=https%3A%2F%2Fchat.zalo.me%2F',
    'Sec-Fetch-Site': 'same-origin',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Dest': 'empty'
}

async def load_login_page(http: Any) -> str:
    url = 'https://id.zalo.me/account?continue=https%3A%2F%2Fchat.zalo.me%2F'
    headers = {'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8', 'accept-language': 'vi-VN,vi;q=0.9,en-US;q=0.8', 'Referer': 'https://chat.zalo.me/'}
    resp = await http.get(url, headers=headers)
    html = resp.text
    match = re.search('https://stc-zlogin\\.zdn\\.vn/main-([\\d.]+)\\.js', html)
    if not match:
        raise ZaloApiError('Không thể lấy phiên bản đăng nhập Zalo từ HTML')
    return match.group(1)

async def qr_get_login_info(http: Any, version: str) -> Dict[str, Any]:
    data = {'continue': 'https://chat.zalo.me/', 'v': version}
    resp = await http.post('https://id.zalo.me/account/logininfo', data=data, headers=ID_HEADERS)
    return resp.json()

async def qr_verify_client(http: Any, version: str) -> Dict[str, Any]:
    data = {'type': 'device', 'continue': 'https://chat.zalo.me/', 'v': version}
    resp = await http.post('https://id.zalo.me/account/verify-client', data=data, headers=ID_HEADERS)
    return resp.json()

async def qr_generate(http: Any, version: str) -> Dict[str, Any]:
    data = {'continue': 'https://chat.zalo.me/', 'v': version}
    resp = await http.post('https://id.zalo.me/account/authen/qr/generate', data=data, headers=ID_HEADERS)
    return resp.json()

async def qr_waiting_scan(http: Any, version: str, code: str) -> Dict[str, Any]:
    while True:
        data = {'code': code, 'continue': 'https://chat.zalo.me/', 'v': version}
        resp = await http.post('https://id.zalo.me/account/authen/qr/waiting-scan', data=data, headers=ID_HEADERS)
        result = resp.json()
        if result.get('error_code') == 8:
            await asyncio.sleep(1.0)
            continue
        return result

async def qr_waiting_confirm(http: Any, version: str, code: str) -> Dict[str, Any]:
    while True:
        data = {'code': code, 'gToken': '', 'gAction': 'CONFIRM_QR', 'continue': 'https://chat.zalo.me/', 'v': version}
        resp = await http.post('https://id.zalo.me/account/authen/qr/waiting-confirm', data=data, headers=ID_HEADERS)
        result = resp.json()
        if result.get('error_code') == 8:
            await asyncio.sleep(1.0)
            continue
        return result

async def qr_check_session(http: Any) -> bool:
    url = 'https://id.zalo.me/account/checksession?continue=https%3A%2F%2Fchat.zalo.me%2Findex.html'
    headers = {'Referer': 'https://id.zalo.me/account?continue=https%3A%2F%2Fchat.zalo.me%2F'}
    resp = await http.get(url, headers=headers)
    return resp.is_success

async def qr_get_user_info(http: Any) -> Dict[str, Any]:
    url = 'https://jr.chat.zalo.me/jr/userinfo'
    headers = {'Referer': 'https://chat.zalo.me/'}
    resp = await http.get(url, headers=headers)
    return resp.json()

async def login_qr(ctx: Any, http: Any, qr_path: str='qr.png', callback: Optional[Callable[[Dict[str, Any]], Any]]=None, timeout: float=100.0) -> Dict[str, Any]:
    version = await load_login_page(http)
    await qr_get_login_info(http, version)
    await qr_verify_client(http, version)
    gen_result = await qr_generate(http, version)
    qr_data = gen_result.get('data')
    if not qr_data or 'image' not in qr_data:
        raise ZaloApiError(f'Không thể tạo QRCode: {gen_result}')
    img_b64 = qr_data['image'].replace('data:image/png;base64,', '')
    img_bytes = base64.b64decode(img_b64)
    Path(qr_path).write_bytes(img_bytes)
    logger.info("Đã tạo mã QR đăng nhập tại '%s'", qr_path)
    if callback:
        cb_payload = {'type': LoginQRCallbackEventType.QRCodeGenerated, 'data': {**qr_data, 'image': img_b64, 'image_bytes': img_bytes, 'qr_path': qr_path}}
        if asyncio.iscoroutinefunction(callback):
            await callback(cb_payload)
        else:
            callback(cb_payload)
    code = qr_data['code']
    scan_result = await qr_waiting_scan(http, version, code)
    if scan_result.get('error_code') != 0:
        raise ZaloApiError(f'Lỗi khi quét QR: {scan_result}')
    if callback:
        cb_payload = {'type': LoginQRCallbackEventType.QRCodeScanned, 'data': scan_result.get('data')}
        if asyncio.iscoroutinefunction(callback):
            await callback(cb_payload)
        else:
            callback(cb_payload)
    confirm_result = await qr_waiting_confirm(http, version, code)
    err = confirm_result.get('error_code', 0)
    if err == -13:
        if callback:
            cb_payload = {'type': LoginQRCallbackEventType.QRCodeDeclined, 'data': {'code': code}}
            if asyncio.iscoroutinefunction(callback):
                await callback(cb_payload)
            else:
                callback(cb_payload)
        raise ZaloApiLoginQRDeclined()
    elif err != 0:
        raise ZaloApiError(f'Lỗi xác nhận QR: {confirm_result}')
    await qr_check_session(http)
    user_info = await qr_get_user_info(http)
    cookies_list = []
    client = getattr(http, '_client', None) or getattr(http, 'client', None)
    if client is not None and getattr(client, 'cookies', None) is not None:
        try:
            for c in client.cookies.jar:
                cookies_list.append({'name': c.name, 'value': c.value, 'domain': c.domain, 'path': c.path, 'key': c.name})
        except Exception:
            cookies_list = []
    if not cookies_list:
        for name, value in getattr(ctx, 'cookies', {}).items():
            cookies_list.append({'name': name, 'value': value, 'key': name})
    result_data = {'cookies': cookies_list, 'userInfo': user_info.get('data', {}).get('info', {})}
    if callback:
        cb_payload = {'type': LoginQRCallbackEventType.GotLoginInfo, 'data': result_data}
        if asyncio.iscoroutinefunction(callback):
            await callback(cb_payload)
        else:
            callback(cb_payload)
    return result_data

class AuthAPI:

    def __init__(self, ctx: Any, http: Any):
        self.ctx = ctx
        self.http = http

    async def login(self, encrypt_params: bool=True) -> Dict[str, Any]:
        return await login(self.ctx, self.http, encrypt_params)

    async def get_server_info(self, encrypt_params: bool=False) -> Dict[str, Any]:
        return await get_server_info(self.ctx, self.http, encrypt_params)

    async def login_qr(self, qr_path: str='qr.png', callback: Optional[Callable[[Dict[str, Any]], Any]]=None) -> Dict[str, Any]:
        return await login_qr(self.ctx, self.http, qr_path, callback)
