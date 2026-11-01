import json
import logging
import time
from typing import Any, Dict, Optional, Union
from ..exceptions import ZaloApiError
from ..models.enums import ReminderRepeatMode, ThreadType
from .base import BaseAPI
logger = logging.getLogger('qtz.apis.boards')

class BoardsAPI(BaseAPI):

    async def create_note(self, group_id: Union[str, int], title: str, pin_act: bool=False) -> Dict[str, Any]:
        params = {'grid': str(group_id), 'type': 0, 'color': -16777216, 'emoji': '', 'startTime': -1, 'duration': -1, 'params': json.dumps({'title': title}, separators=(',', ':')), 'repeat': 0, 'src': 1, 'imei': self.ctx.imei, 'pinAct': 1 if pin_act else 0}
        base_gb = self.get_service_url('group_board', 'https://tt-group-wpa.chat.zalo.me')
        endpoint = f'{base_gb}/api/board/topic/createv2'
        return await self.post_encrypted(endpoint, params)

    async def edit_note(self, group_id: Union[str, int], topic_id: str, title: str, pin_act: bool=False) -> Dict[str, Any]:
        params = {'grid': str(group_id), 'type': 0, 'color': -16777216, 'emoji': '', 'startTime': -1, 'duration': -1, 'params': json.dumps({'title': title}, separators=(',', ':')), 'topicId': topic_id, 'repeat': 0, 'imei': self.ctx.imei, 'pinAct': 1 if pin_act else 2}
        base_gb = self.get_service_url('group_board', 'https://tt-group-wpa.chat.zalo.me')
        endpoint = f'{base_gb}/api/board/topic/updatev2'
        return await self.post_encrypted(endpoint, params)

    async def create_reminder(self, thread_id: Union[str, int], title: str, start_time: Optional[int]=None, repeat: ReminderRepeatMode=ReminderRepeatMode.None_, emoji: str='⏰', thread_type: ThreadType=ThreadType.User, pin_act: bool=False) -> Dict[str, Any]:
        actual_time = start_time if start_time is not None else int(time.time() * 1000)
        repeat_val = repeat.value if isinstance(repeat, ReminderRepeatMode) else repeat
        base_gb = self.get_service_url('group_board', 'https://tt-group-wpa.chat.zalo.me')
        if thread_type == ThreadType.User:
            obj_data = {'toUid': str(thread_id), 'type': 0, 'color': -16245706, 'emoji': emoji, 'startTime': actual_time, 'duration': -1, 'params': {'title': title}, 'needPin': False, 'repeat': repeat_val, 'creatorUid': self.ctx.uid, 'src': 1}
            params = {'objectData': json.dumps(obj_data, separators=(',', ':')), 'imei': self.ctx.imei}
            endpoint = f'{base_gb}/api/board/oneone/create'
        else:
            params = {'grid': str(thread_id), 'type': 1, 'color': -16245706, 'emoji': emoji, 'startTime': actual_time, 'duration': -1, 'params': json.dumps({'title': title}, separators=(',', ':')), 'repeat': repeat_val, 'src': 1, 'imei': self.ctx.imei, 'pinAct': 1 if pin_act else 0}
            endpoint = f'{base_gb}/api/board/topic/createv2'
        return await self.post_encrypted(endpoint, params)

    async def get_friend_board_list(self, conversation_id: Union[str, int]) -> Dict[str, Any]:
        base_fb = self.get_service_url('friend_board', 'https://tt-group-wpa.chat.zalo.me')
        endpoint = f'{base_fb}/api/friendboard/list'
        params = {'conversationId': str(conversation_id), 'version': 0, 'imei': self.ctx.imei}
        return await self.get_signed(endpoint, params)
qtz_board = BoardsAPI
