import json
import logging
from typing import Any, Callable, Dict, List, Optional, Union
import httpx
from ..crypto.aes import encode_aes
from ..crypto.signer import get_sign_key
from ..exceptions import ZaloApiError
logger = logging.getLogger('qtz.apis.base')
DEFAULT_SERVICE_MAP: Dict[str, List[str]] = {'other_contact': ['https://vbcontact-wpa.chat.zalo.me'], 'chat_e2e': ['https://tt-e2e-chat.chat.zalo.me'], 'workspace': ['https://workspace.chat.zalo.me'], 'catalog': ['https://catalog.chat.zalo.me'], 'boards': ['https://board-wpa.chat.zalo.me'], 'downloadStickerUrl': ['https://api.chat.zalo.me/api/emoticon/sticker/webpc'], 'sp_contact': ['https://spcontact-wpa.chat.zalo.me'], 'media_store_send2me': ['https://mediasend2me-wpa.chat.zalo.me'], 'push_act': ['https://push-act-wpa.chat.zalo.me'], 'aext': ['https://aextra-wpa.chat.zalo.me'], 'group_poll': ['https://tt-group-wpa.chat.zalo.me'], 'group_cloud_message': ['https://tt-group-cm.chat.zalo.me'], 'media_store': ['https://media-wpa.chat.zalo.me'], 'file': ['https://tt-files-wpa.chat.zalo.me'], 'auto_reply': ['https://auto-rep-msg.chat.zalo.me'], 'sync_action': ['https://action-sync-wpa.chat.zalo.me'], 'friendLan': ['https://friendlan-wpa.chat.zalo.me'], 'friend': ['https://tt-friend-wpa.chat.zalo.me'], 'alias': ['https://tt-alias-wpa.chat.zalo.me'], 'zimsg': ['https://zimsg.chat.zalo.me'], 'group_board': ['https://groupboard-wpa.chat.zalo.me'], 'conversation': ['https://tt-convers-wpa.chat.zalo.me'], 'group': ['https://tt-group-wpa.chat.zalo.me'], 'fallback_LP': ['https://hws.chat.zalo.me'], 'friend_board': ['https://friendboard-wpa.chat.zalo.me'], 'zavi': ['https://wpa.zaloapp.com'], 'reaction': ['https://reaction.chat.zalo.me'], 'voice_call': ['https://voicecall-wpa.chat.zalo.me'], 'profile': ['https://tt-profile-wpa.chat.zalo.me'], 'sticker': ['https://tt-sticker-wpa.chat.zalo.me'], 'label': ['https://label-wpa.chat.zalo.me'], 'consent': ['https://consent.zalo.me'], 'zcloud': ['https://zcld.chat.zalo.me'], 'chat': ['https://tt-chat1-wpa.chat.zalo.me', 'https://tt-chat2-wpa.chat.zalo.me', 'https://tt-chat3-wpa.chat.zalo.me', 'https://tt-chat4-wpa.chat.zalo.me'], 'todoUrl': ['https://task.chat.zalo.me'], 'recent_search': ['https://recentsearch.chat.zalo.me'], 'group_e2e': ['https://tt-e2e-group.chat.zalo.me'], 'quick_message': ['https://quickmessage.chat.zalo.me']}

class BaseAPI:

    def __init__(self, ctx: Any, http: Any, service_map: Optional[Dict[str, List[str]]]=None):
        self.ctx = ctx
        self.http = http
        self.service_map = dict(DEFAULT_SERVICE_MAP)
        if service_map:
            self.service_map.update(service_map)

    def get_service_url(self, service: str, default: str='') -> str:
        val = self.service_map.get(service)
        if isinstance(val, str) and val:
            return val
        if isinstance(val, (list, tuple)) and len(val) > 0:
            return val[0]
        if default:
            return default
        default_val = DEFAULT_SERVICE_MAP.get(service)
        if isinstance(default_val, (list, tuple)) and len(default_val) > 0:
            return default_val[0]
        if isinstance(default_val, str):
            return default_val
        return ''

    def make_url(self, base_url: str, params: Optional[Dict[str, Any]]=None, with_api_version: bool=True) -> str:
        return self.ctx.make_url(base_url, params, with_api_version)

    def encode_params(self, params: Dict[str, Any]) -> str:
        json_str = json.dumps(params, ensure_ascii=False, separators=(',', ':'))
        enc = encode_aes(self.ctx.secret_key, json_str)
        if not enc:
            raise ZaloApiError('Mã hoá AES tham số thất bại')
        return enc

    def sign(self, api_name: str, params: Dict[str, Any]) -> str:
        return get_sign_key(api_name, params)

    async def post_encrypted(self, url: str, params: Dict[str, Any], query_params: Optional[Dict[str, Any]]=None, callback: Optional[Callable[[Any], Any]]=None) -> Any:
        enc_params = self.encode_params(params)
        body = {'params': enc_params}
        full_url = self.make_url(url, query_params)
        resp = await self.http.post(full_url, data=body)
        return await self.http.resolve_response(resp, callback=callback)

    async def get_signed(self, url: str, params: Dict[str, Any], query_params: Optional[Dict[str, Any]]=None, callback: Optional[Callable[[Any], Any]]=None) -> Any:
        enc_params = self.encode_params(params)
        q = dict(query_params or {})
        q['params'] = enc_params
        full_url = self.make_url(url, q)
        resp = await self.http.get(full_url)
        return await self.http.resolve_response(resp, callback=callback)
QTZBaseAPI = BaseAPI
