import json
import logging
from typing import Any, Dict, List, Optional, Union
from ..exceptions import ZaloApiError
from ..models.poll import PollOption
from .base import BaseAPI
logger = logging.getLogger('qtz.apis.polls')

class PollsAPI(BaseAPI):

    async def create_poll(self, group_id: Union[str, int], question: str, options: List[Union[str, PollOption]], expired_time: int=0, allow_multi_choices: bool=False, allow_add_new_option: bool=False, hide_vote_preview: bool=False, is_anonymous: bool=False) -> Dict[str, Any]:
        if not question:
            raise ZaloApiError('Câu hỏi bình chọn không được để trống')
        if not options:
            raise ZaloApiError('Cần ít nhất một lựa chọn để tạo bình chọn')
        opt_texts = [opt.content if isinstance(opt, PollOption) else str(opt) for opt in options]
        params = {'group_id': str(group_id), 'question': question, 'options': opt_texts, 'expired_time': expired_time, 'pinAct': False, 'allow_multi_choices': allow_multi_choices, 'allow_add_new_option': allow_add_new_option, 'is_hide_vote_preview': hide_vote_preview, 'is_anonymous': is_anonymous, 'poll_type': 0, 'src': 1, 'imei': self.ctx.imei}
        base_group = self.get_service_url('group', 'https://tt-group-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/poll/create'
        return await self.post_encrypted(endpoint, params)

    async def get_poll_detail(self, poll_id: Union[str, int]) -> Dict[str, Any]:
        if not poll_id:
            raise ZaloApiError('Thiếu ID bình chọn')
        params = {'poll_id': int(poll_id), 'imei': self.ctx.imei}
        base_group = self.get_service_url('group', 'https://tt-group-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/poll/detail'
        return await self.post_encrypted(endpoint, params)

    async def vote_poll(self, poll_id: Union[str, int], option_ids: Union[int, List[int]]) -> Dict[str, Any]:
        opts = [option_ids] if isinstance(option_ids, int) else option_ids
        params = {'poll_id': int(poll_id), 'option_ids': opts, 'imei': self.ctx.imei}
        base_group = self.get_service_url('group', 'https://tt-group-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/poll/vote'
        return await self.get_signed(endpoint, params)

    async def add_poll_options(self, poll_id: Union[str, int], new_options: List[str], voted_option_ids: Optional[List[int]]=None) -> Dict[str, Any]:
        params = {'poll_id': int(poll_id), 'new_options': json.dumps(new_options, separators=(',', ':')), 'voted_option_ids': voted_option_ids or []}
        base_group = self.get_service_url('group', 'https://tt-group-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/poll/option/add'
        return await self.get_signed(endpoint, params)

    async def lock_poll(self, poll_id: Union[str, int]) -> Dict[str, Any]:
        params = {'poll_id': int(poll_id), 'imei': self.ctx.imei}
        base_group = self.get_service_url('group', 'https://tt-group-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/poll/end'
        return await self.post_encrypted(endpoint, params)

    async def share_poll(self, poll_id: Union[str, int]) -> Dict[str, Any]:
        params = {'poll_id': int(poll_id), 'imei': self.ctx.imei}
        base_group = self.get_service_url('group', 'https://tt-group-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/poll/share'
        return await self.post_encrypted(endpoint, params)
qtz_poll = PollsAPI
