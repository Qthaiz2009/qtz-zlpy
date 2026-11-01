import json
import logging
import time
from typing import Any, Dict, Optional, Union
from ..exceptions import ZaloApiError
from ..models.enums import Reactions, ThreadType
from .base import BaseAPI
logger = logging.getLogger('qtz.apis.reactions')
REACTION_TYPE_MAP: Dict[Union[Reactions, str], int] = {Reactions.HAHA: 0, Reactions.LIKE: 3, Reactions.HEART: 5, Reactions.WOW: 32, Reactions.CRY: 2, Reactions.ANGRY: 20, Reactions.KISS: 8, Reactions.TEARS_OF_JOY: 7, Reactions.SHIT: 66, Reactions.ROSE: 120, Reactions.BROKEN_HEART: 65, Reactions.DISLIKE: 4, Reactions.LOVE: 29, Reactions.CONFUSED: 51, Reactions.WINK: 45, Reactions.FADE: 121, Reactions.SUN: 67, Reactions.BIRTHDAY: 126, Reactions.BOMB: 127, Reactions.OK: 68, Reactions.PEACE: 69, Reactions.THANKS: 70, Reactions.PUNCH: 71, Reactions.SHARE: 72, Reactions.PRAY: 73, Reactions.NO: 131, Reactions.BAD: 132, Reactions.LOVE_YOU: 133, Reactions.SAD: 1, Reactions.BEER: 99}

class ReactionsAPI(BaseAPI):

    async def add_reaction(self, icon: Union[Reactions, str, Dict[str, Any]], msg_id: Union[str, int], cli_msg_id: Union[str, int], thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User) -> Dict[str, Any]:
        thread_id_str = str(thread_id)
        is_group = thread_type == ThreadType.Group
        if isinstance(icon, dict):
            r_type = icon.get('rType', -1)
            source = icon.get('source', 6)
            r_icon = icon.get('icon', '')
        else:
            r_type = REACTION_TYPE_MAP.get(icon, -1)
            source = 6
            r_icon = icon.value if isinstance(icon, Reactions) else str(icon)
        inner_message = {'rMsg': [{'gMsgID': int(msg_id), 'cMsgID': int(cli_msg_id), 'msgType': 1}], 'rIcon': r_icon, 'rType': r_type, 'source': source}
        params: Dict[str, Any] = {'react_list': [{'message': json.dumps(inner_message, separators=(',', ':')), 'clientId': int(time.time() * 1000)}]}
        base_reaction = self.get_service_url('reaction', 'https://reaction-wpa.chat.zalo.me')
        if is_group:
            params['grid'] = thread_id_str
            params['imei'] = self.ctx.imei
            endpoint = f'{base_reaction}/api/group/reaction'
        else:
            params['toid'] = thread_id_str
            endpoint = f'{base_reaction}/api/message/reaction'

        def parse_reaction_res(result: Any) -> Any:
            data = result.get('data', result) if isinstance(result, dict) else result
            if isinstance(data, dict) and isinstance(data.get('msgIds'), str):
                try:
                    data['msgIds'] = json.loads(data['msgIds'])
                except Exception:
                    pass
            return data
        return await self.post_encrypted(endpoint, params, callback=parse_reaction_res)
qtz_reaction = ReactionsAPI
