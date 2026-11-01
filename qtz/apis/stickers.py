import asyncio
import logging
import time
from typing import Any, Dict, List, Optional, Union
from ..exceptions import ZaloApiError
from ..models.enums import ThreadType
from ..models.sticker import Sticker
from .base import BaseAPI
logger = logging.getLogger('qtz.apis.stickers')

class StickersAPI(BaseAPI):

    async def send_sticker(self, sticker: Union[Sticker, Dict[str, Any]], thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User) -> Dict[str, Any]:
        stk = sticker.to_dict() if isinstance(sticker, Sticker) else sticker
        stk_id = stk.get('id') or stk.get('stickerId')
        cate_id = stk.get('cateId')
        stk_type = stk.get('type')
        if stk_id is None:
            raise ZaloApiError('Thiếu ID nhãn dán (sticker id)')
        if cate_id is None:
            raise ZaloApiError('Thiếu ID danh mục nhãn dán (cateId)')
        if stk_type is None:
            raise ZaloApiError('Thiếu loại nhãn dán (type)')
        thread_id_str = str(thread_id)
        is_group = thread_type == ThreadType.Group
        params: Dict[str, Any] = {'stickerId': stk_id, 'cateId': cate_id, 'type': stk_type, 'clientId': int(time.time() * 1000), 'imei': self.ctx.imei, 'zsource': 101}
        base_chat = self.get_service_url('chat', 'https://tt-chat3-wpa.chat.zalo.me')
        base_group = self.get_service_url('group', 'https://tt-group-wpa.chat.zalo.me')
        if is_group:
            params['grid'] = thread_id_str
            endpoint = f'{base_group}/api/group/sticker'
        else:
            params['toid'] = thread_id_str
            endpoint = f'{base_chat}/api/message/sticker'
        return await self.post_encrypted(endpoint, params, query_params={'nretry': '0'})

    async def get_stickers(self, keyword: str) -> List[int]:
        if not keyword:
            raise ZaloApiError('Từ khoá tìm kiếm sticker không được để trống')
        base_sticker = self.get_service_url('sticker', 'https://tt-sticker-wpa.chat.zalo.me')
        endpoint = f'{base_sticker}/api/message/sticker/suggest/stickers'
        params = {'keyword': keyword, 'gif': 1, 'guggy': 0, 'imei': self.ctx.imei}

        def parse_suggestions(result: Any) -> List[int]:
            data = result.get('data', result) if isinstance(result, dict) else result
            sticker_ids = []
            if isinstance(data, dict):
                sugg = data.get('sugg_sticker', [])
                for item in sugg:
                    if isinstance(item, dict) and 'sticker_id' in item:
                        sticker_ids.append(item['sticker_id'])
            return sticker_ids
        return await self.get_signed(endpoint, params, callback=parse_suggestions)

    async def get_stickers_detail(self, sticker_ids: Union[int, str, List[Union[int, str]]]) -> List[Dict[str, Any]]:
        s_ids = [sticker_ids] if not isinstance(sticker_ids, list) else sticker_ids
        if not s_ids:
            raise ZaloApiError('Thiếu danh sách ID nhãn dán')
        base_sticker = self.get_service_url('sticker', 'https://tt-sticker-wpa.chat.zalo.me')
        endpoint = f'{base_sticker}/api/message/sticker/sticker_detail'

        async def fetch_single(sid: Union[int, str]) -> Optional[Dict[str, Any]]:
            try:
                params = {'sid': int(sid)}
                enc_params = self.encode_params(params)
                full_url = self.make_url(endpoint, {'params': enc_params})
                resp = await self.http.get(full_url)
                return await self.http.resolve_response(resp)
            except Exception as e:
                logger.error('Lấy chi tiết sticker %s thất bại: %s', sid, e)
                return None
        tasks = [fetch_single(sid) for sid in s_ids]
        results = await asyncio.gather(*tasks)
        return [r for r in results if r is not None]

    async def get_sticker_category_detail(self, cate_id: Union[int, str]) -> Dict[str, Any]:
        base_sticker = self.get_service_url('sticker', 'https://tt-sticker-wpa.chat.zalo.me')
        endpoint = f'{base_sticker}/api/message/sticker/category/sticker_detail'
        params = {'cid': int(cate_id)}
        return await self.get_signed(endpoint, params)

    async def search_sticker(self, keyword: str, limit: int=50) -> Dict[str, Any]:
        base_sticker = self.get_service_url('sticker', 'https://tt-sticker-wpa.chat.zalo.me')
        endpoint = f'{base_sticker}/api/message/sticker/search'
        params = {'keyword': keyword, 'limit': limit, 'srcType': 0, 'imei': self.ctx.imei}
        return await self.get_signed(endpoint, params)
qtz_sticker = StickersAPI
