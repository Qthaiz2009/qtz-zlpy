import json
import logging
from typing import Any, Dict, List, Optional, Union
from ..exceptions import ZaloApiError
from ..models.enums import AvatarSize
from .base import BaseAPI
logger = logging.getLogger('qtz.apis.users')

def _format_vn_phone(phone: str, language: str) -> str:
    cleaned = phone.strip()
    if cleaned.startswith('0') and language == 'vi':
        return f'84{cleaned[1:]}'
    return cleaned

class UsersAPI(BaseAPI):

    async def get_user_info(self, user_ids: Union[str, int, List[Union[str, int]]], avatar_size: AvatarSize=AvatarSize.Small) -> Dict[str, Any]:
        if not user_ids:
            raise ZaloApiError('Thiếu ID người dùng')
        u_ids = [str(u) for u in (user_ids if isinstance(user_ids, list) else [user_ids])]
        f_map = [f'{u}_0' if '_' not in u else u for u in u_ids]
        extra_ver = getattr(self.ctx, 'extra_ver', None)
        phonebook_ver = extra_ver.get('phonebook', 0) if isinstance(extra_ver, dict) else 0
        params = {'phonebook_version': phonebook_ver, 'friend_pversion_map': f_map, 'avatar_size': avatar_size.value if isinstance(avatar_size, AvatarSize) else avatar_size, 'language': self.ctx.language, 'show_online_status': 1, 'imei': self.ctx.imei}
        base_profile = self.get_service_url('profile', 'https://tt-profile-wpa.chat.zalo.me')
        endpoint = f'{base_profile}/api/social/friend/getprofiles/v2'
        return await self.get_signed(endpoint, params)

    async def find_user(self, phone_number: str, avatar_size: AvatarSize=AvatarSize.Large) -> Dict[str, Any]:
        if not phone_number:
            raise ZaloApiError('Thiếu số điện thoại tìm kiếm')
        phone = _format_vn_phone(phone_number, self.ctx.language)
        params = {'phone': phone, 'avatar_size': avatar_size.value if isinstance(avatar_size, AvatarSize) else avatar_size, 'language': self.ctx.language, 'imei': self.ctx.imei, 'reqSrc': 40}
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/profile/get'
        return await self.get_signed(endpoint, params)

    async def find_user_by_username(self, username: str, avatar_size: AvatarSize=AvatarSize.Large) -> Dict[str, Any]:
        params = {'user_name': username, 'avatar_size': avatar_size.value if isinstance(avatar_size, AvatarSize) else avatar_size}
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/search/by-user-name'
        return await self.get_signed(endpoint, params)

    async def get_multi_users_by_phones(self, phone_numbers: List[str], avatar_size: AvatarSize=AvatarSize.Large) -> Dict[str, Any]:
        if not phone_numbers:
            raise ZaloApiError('Thiếu danh sách số điện thoại')
        phones = [_format_vn_phone(p, self.ctx.language) for p in phone_numbers]
        params = {'phones': phones, 'avatar_size': avatar_size.value if isinstance(avatar_size, AvatarSize) else avatar_size, 'language': self.ctx.language}
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/profile/multiget'
        return await self.get_signed(endpoint, params)

    async def get_all_friends(self, count: int=20000, page: int=1, avatar_size: AvatarSize=AvatarSize.Small) -> Dict[str, Any]:
        params = {'incInvalid': 1, 'page': page, 'count': count, 'avatar_size': avatar_size.value if isinstance(avatar_size, AvatarSize) else avatar_size, 'actiontime': 0, 'imei': self.ctx.imei}
        base_profile = self.get_service_url('profile', 'https://tt-profile-wpa.chat.zalo.me')
        endpoint = f'{base_profile}/api/social/friend/getfriends'
        return await self.get_signed(endpoint, params)

    async def get_friend_onlines(self) -> Dict[str, Any]:
        base_profile = self.get_service_url('profile', 'https://tt-profile-wpa.chat.zalo.me')
        endpoint = f'{base_profile}/api/social/friend/onlines'
        params = {'imei': self.ctx.imei}

        def parse_onlines(result: Any) -> Any:
            data = result.get('data', result) if isinstance(result, dict) else result
            if isinstance(data, dict) and isinstance(data.get('onlines'), list):
                for item in data['onlines']:
                    st = item.get('status')
                    if isinstance(st, str):
                        try:
                            parsed_st = json.loads(st)
                            if isinstance(parsed_st, dict) and 'status' in parsed_st:
                                item['status'] = parsed_st['status']
                        except Exception:
                            pass
            return data
        return await self.get_signed(endpoint, params, callback=parse_onlines)

    async def get_close_friends(self) -> Dict[str, Any]:
        base_profile = self.get_service_url('profile', 'https://tt-profile-wpa.chat.zalo.me')
        endpoint = f'{base_profile}/api/social/friend/getclosedfriends'
        return await self.get_signed(endpoint, {})

    async def get_friend_recommendations(self) -> Dict[str, Any]:
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/recommendsv2/list'
        params = {'imei': self.ctx.imei}
        return await self.get_signed(endpoint, params)

    async def get_sent_friend_request(self) -> Dict[str, Any]:
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/requested/list'
        params = {'imei': self.ctx.imei}
        return await self.get_signed(endpoint, params)

    async def get_friend_request_status(self, friend_id: Union[str, int]) -> Dict[str, Any]:
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/reqstatus'
        params = {'fid': str(friend_id), 'imei': self.ctx.imei}
        return await self.get_signed(endpoint, params)

    async def send_friend_request(self, user_id: Union[str, int], msg: str='') -> Dict[str, Any]:
        target_uid = str(user_id)
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/sendreq'
        params = {'toid': target_uid, 'msg': msg, 'reqsrc': 30, 'imei': self.ctx.imei, 'language': self.ctx.language, 'srcParams': json.dumps({'uidTo': target_uid}, separators=(',', ':'))}
        return await self.post_encrypted(endpoint, params)

    async def accept_friend_request(self, friend_id: Union[str, int]) -> Dict[str, Any]:
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/accept'
        params = {'fid': str(friend_id), 'language': self.ctx.language}
        return await self.post_encrypted(endpoint, params)

    async def reject_friend_request(self, friend_id: Union[str, int]) -> Dict[str, Any]:
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/reject'
        params = {'fid': str(friend_id)}
        return await self.post_encrypted(endpoint, params)

    async def undo_friend_request(self, friend_id: Union[str, int]) -> Dict[str, Any]:
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/undo'
        params = {'fid': str(friend_id)}
        return await self.post_encrypted(endpoint, params)

    async def remove_friend(self, friend_id: Union[str, int]) -> Dict[str, Any]:
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/remove'
        params = {'fid': str(friend_id), 'imei': self.ctx.imei}
        return await self.post_encrypted(endpoint, params)

    async def block_user(self, user_id: Union[str, int]) -> Dict[str, Any]:
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/block'
        params = {'fid': str(user_id), 'imei': self.ctx.imei}
        return await self.post_encrypted(endpoint, params)

    async def unblock_user(self, user_id: Union[str, int]) -> Dict[str, Any]:
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/unblock'
        params = {'fid': str(user_id), 'imei': self.ctx.imei}
        return await self.post_encrypted(endpoint, params)

    async def change_friend_alias(self, alias: str, friend_id: Union[str, int]) -> Dict[str, Any]:
        base_alias = self.get_service_url('alias', 'https://tt-alias-wpa.chat.zalo.me')
        endpoint = f'{base_alias}/api/alias/update'
        params = {'friendId': str(friend_id), 'alias': alias, 'imei': self.ctx.imei}
        return await self.get_signed(endpoint, params)

    async def remove_friend_alias(self, friend_id: Union[str, int]) -> Dict[str, Any]:
        base_alias = self.get_service_url('alias', 'https://tt-alias-wpa.chat.zalo.me')
        endpoint = f'{base_alias}/api/alias/remove'
        params = {'friendId': str(friend_id)}
        return await self.get_signed(endpoint, params)

    async def block_view_feed(self, user_id: Union[str, int], is_block: bool=True) -> Dict[str, Any]:
        base_friend = self.get_service_url('friend', 'https://tt-friend-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/feed/block'
        params = {'fid': str(user_id), 'isBlockFeed': 1 if is_block else 0, 'imei': self.ctx.imei}
        return await self.post_encrypted(endpoint, params)
qtz_users = UsersAPI
