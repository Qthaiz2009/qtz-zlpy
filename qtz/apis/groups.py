import json
import logging
import time
from typing import Any, Dict, List, Optional, Union
from ..exceptions import ZaloApiError
from ..models.attachment import AttachmentSource
from ..utils import format_time_full, get_file_bytes, get_media_metadata
from .base import BaseAPI
logger = logging.getLogger('qtz.apis.groups')

class GroupsAPI(BaseAPI):

    async def create_group(self, members: List[Union[str, int]], name: Optional[str]=None, avatar_source: Optional[AttachmentSource]=None) -> Dict[str, Any]:
        if not members:
            raise ZaloApiError('Nhóm phải có ít nhất một thành viên khác ngoài bạn')
        member_strs = [str(m) for m in members]
        now_ms = int(time.time() * 1000)
        params: Dict[str, Any] = {'clientId': now_ms, 'gname': name if name else str(now_ms), 'gdesc': None, 'members': member_strs, 'membersTypes': [-1] * len(member_strs), 'nameChanged': 1 if name else 0, 'createLink': 1, 'clientLang': self.ctx.language, 'imei': self.ctx.imei, 'zsource': 601}
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/create/v2'
        enc_params = self.encode_params(params)
        full_url = self.make_url(endpoint, {'params': enc_params})
        resp = await self.http.post(full_url)
        data = await self.http.resolve_response(resp)
        group_id = data.get('groupId')
        if avatar_source and group_id:
            try:
                await self.change_group_avatar(avatar_source, group_id)
            except Exception as e:
                logger.error('Đổi ảnh đại diện nhóm thất bại sau khi tạo: %s', e)
        return data

    async def get_group_info(self, group_ids: Union[str, int, List[Union[str, int]]]) -> Dict[str, Any]:
        g_ids = [str(g) for g in (group_ids if isinstance(group_ids, list) else [group_ids])]
        grid_ver_map = {gid: 0 for gid in g_ids}
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/getmg-v2'
        params = {'gridVerMap': json.dumps(grid_ver_map, separators=(',', ':'))}
        return await self.post_encrypted(endpoint, params)

    async def get_all_groups(self) -> Dict[str, Any]:
        base_poll = self.get_service_url('group_poll', 'https://group-poll-wpa.chat.zalo.me')
        endpoint = f'{base_poll}/api/group/getlg/v4'
        resp = await self.http.get(endpoint)
        return await self.http.resolve_response(resp)

    async def get_group_members_info(self, member_ids: Union[str, int, List[Union[str, int]]]) -> Dict[str, Any]:
        m_ids = [str(m) for m in (member_ids if isinstance(member_ids, list) else [member_ids])]
        f_map = [f'{m}_0' if not m.endswith('_0') else m for m in m_ids]
        base_profile = self.get_service_url('profile', 'https://profile-wpa.chat.zalo.me')
        endpoint = f'{base_profile}/api/social/group/members'
        params = {'friend_pversion_map': f_map}
        return await self.get_signed(endpoint, params)

    async def add_user_to_group(self, member_ids: Union[str, int, List[Union[str, int]]], group_id: Union[str, int]) -> Dict[str, Any]:
        m_ids = [str(m) for m in (member_ids if isinstance(member_ids, list) else [member_ids])]
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/invite/v2'
        params = {'grid': str(group_id), 'members': m_ids, 'memberTypes': [-1] * len(m_ids), 'imei': self.ctx.imei, 'clientLang': self.ctx.language}
        return await self.post_encrypted(endpoint, params)

    async def remove_user_from_group(self, member_ids: Union[str, int, List[Union[str, int]]], group_id: Union[str, int]) -> Dict[str, Any]:
        m_ids = [str(m) for m in (member_ids if isinstance(member_ids, list) else [member_ids])]
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/kickout'
        params = {'grid': str(group_id), 'members': m_ids, 'imei': self.ctx.imei}
        return await self.post_encrypted(endpoint, params)

    async def change_group_name(self, name: str, group_id: Union[str, int]) -> Dict[str, Any]:
        g_name = name.strip() or str(int(time.time() * 1000))
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/updateinfo'
        params = {'grid': str(group_id), 'gname': g_name, 'imei': self.ctx.imei}
        return await self.post_encrypted(endpoint, params)

    async def change_group_avatar(self, avatar_source: AttachmentSource, group_id: Union[str, int]) -> Dict[str, Any]:
        file_bytes, filename, total_size = get_file_bytes(avatar_source)
        meta = get_media_metadata(avatar_source)
        now_ms = int(time.time() * 1000)
        grid_str = str(group_id)
        time_suffix = format_time_full(now_ms)
        params = {'grid': grid_str, 'avatarSize': 120, 'clientId': f'g{grid_str}{time_suffix}', 'imei': self.ctx.imei, 'originWidth': meta.width or 1080, 'originHeight': meta.height or 1080}
        base_file = self.get_service_url('file', 'https://file3-wpa.chat.zalo.me')
        endpoint = f'{base_file}/api/group/upavatar'
        enc_params = self.encode_params(params)
        full_url = self.make_url(endpoint, {'params': enc_params})
        files = {'fileContent': (filename or 'avatar.jpg', file_bytes, 'image/jpeg')}
        resp = await self.http.post(full_url, files=files)
        return await self.http.resolve_response(resp)

    async def change_group_owner(self, new_admin_id: Union[str, int], group_id: Union[str, int]) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/change-owner'
        params = {'grid': str(group_id), 'newAdminId': str(new_admin_id), 'imei': self.ctx.imei, 'language': self.ctx.language}
        return await self.get_signed(endpoint, params)

    async def add_group_deputy(self, member_ids: Union[str, int, List[Union[str, int]]], group_id: Union[str, int]) -> Dict[str, Any]:
        m_ids = [str(m) for m in (member_ids if isinstance(member_ids, list) else [member_ids])]
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/admins/add'
        params = {'grid': str(group_id), 'members': m_ids, 'imei': self.ctx.imei}
        return await self.get_signed(endpoint, params)

    async def remove_group_deputy(self, member_ids: Union[str, int, List[Union[str, int]]], group_id: Union[str, int]) -> Dict[str, Any]:
        m_ids = [str(m) for m in (member_ids if isinstance(member_ids, list) else [member_ids])]
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/admins/remove'
        params = {'grid': str(group_id), 'members': m_ids, 'imei': self.ctx.imei}
        return await self.get_signed(endpoint, params)

    async def update_group_settings(self, options: Dict[str, Any], group_id: Union[str, int]) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/setting/update'
        params = {'blockName': 1 if options.get('blockName') else 0, 'signAdminMsg': 1 if options.get('signAdminMsg') else 0, 'setTopicOnly': 1 if options.get('setTopicOnly') else 0, 'enableMsgHistory': 1 if options.get('enableMsgHistory') else 0, 'joinAppr': 1 if options.get('joinAppr') else 0, 'lockCreatePost': 1 if options.get('lockCreatePost') else 0, 'lockCreatePoll': 1 if options.get('lockCreatePoll') else 0, 'lockSendMsg': 1 if options.get('lockSendMsg') else 0, 'lockViewMember': 1 if options.get('lockViewMember') else 0, 'bannFeature': 0, 'dirtyMedia': 0, 'banDuration': 0, 'blocked_members': [], 'grid': str(group_id), 'imei': self.ctx.imei}
        return await self.get_signed(endpoint, params)

    async def leave_group(self, group_id: Union[str, int], silent: bool=False) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/leave'
        params = {'grids': [str(group_id)], 'imei': self.ctx.imei, 'silent': 1 if silent else 0, 'language': self.ctx.language}
        return await self.post_encrypted(endpoint, params)

    async def disperse_group(self, group_id: Union[str, int]) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/disperse'
        params = {'grid': str(group_id), 'imei': self.ctx.imei}
        return await self.post_encrypted(endpoint, params)

    async def add_group_blocked_member(self, member_ids: Union[str, int, List[Union[str, int]]], group_id: Union[str, int]) -> Dict[str, Any]:
        m_ids = [str(m) for m in (member_ids if isinstance(member_ids, list) else [member_ids])]
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/blockedmems/add'
        params = {'grid': str(group_id), 'members': m_ids}
        return await self.get_signed(endpoint, params)

    async def remove_group_blocked_member(self, member_ids: Union[str, int, List[Union[str, int]]], group_id: Union[str, int]) -> Dict[str, Any]:
        m_ids = [str(m) for m in (member_ids if isinstance(member_ids, list) else [member_ids])]
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/blockedmems/remove'
        params = {'grid': str(group_id), 'members': m_ids}
        return await self.get_signed(endpoint, params)

    async def get_group_blocked_members(self, group_id: Union[str, int], page: int=1, count: int=50) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/blockedmems/list'
        params = {'grid': str(group_id), 'page': page, 'count': count, 'imei': self.ctx.imei}
        return await self.get_signed(endpoint, params)

    async def get_pending_group_members(self, group_id: Union[str, int]) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/pending-mems/list'
        params = {'grid': str(group_id), 'imei': self.ctx.imei}
        return await self.get_signed(endpoint, params)

    async def enable_group_link(self, group_id: Union[str, int]) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/link/new'
        params = {'grid': str(group_id), 'imei': self.ctx.imei}
        return await self.get_signed(endpoint, params)

    async def disable_group_link(self, group_id: Union[str, int]) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/link/disable'
        params = {'grid': str(group_id)}
        return await self.get_signed(endpoint, params)

    async def get_group_link_info(self, link: str, member_page: int=1) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/link/ginfo'
        params = {'link': link, 'avatar_size': 120, 'member_avatar_size': 120, 'mpage': member_page}
        return await self.get_signed(endpoint, params)

    async def join_group_link(self, link: str) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/link/join'
        params = {'link': link, 'clientLang': self.ctx.language}
        return await self.get_signed(endpoint, params)

    async def get_group_invite_box_list(self, mpage: int=1, page: int=0, inv_per_page: int=12, mcount: int=10) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/inv-box/list'
        params = {'mpage': mpage, 'page': page, 'invPerPage': inv_per_page, 'mcount': mcount, 'lastGroupId': None, 'avatar_size': 120, 'member_avatar_size': 120}
        return await self.get_signed(endpoint, params)

    async def join_group_invite_box(self, group_id: Union[str, int]) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/inv-box/join'
        params = {'grid': str(group_id), 'lang': self.ctx.language}
        return await self.get_signed(endpoint, params)

    async def delete_group_invite_box(self, group_id: Union[str, int, List[Union[str, int]]], block_future_invite: bool=False) -> Dict[str, Any]:
        grids = [str(g) for g in (group_id if isinstance(group_id, list) else [group_id])]
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/inv-box/mdel-inv'
        params = {'invitations': json.dumps([{'grid': gid} for gid in grids], separators=(',', ':')), 'block': 1 if block_future_invite else 0}
        return await self.get_signed(endpoint, params)

    async def invite_user_to_groups(self, user_id: Union[str, int], group_ids: Union[str, int, List[Union[str, int]]]) -> Dict[str, Any]:
        grids = [str(g) for g in (group_ids if isinstance(group_ids, list) else [group_ids])]
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/invite/multi'
        params = {'grids': grids, 'member': str(user_id), 'memberType': -1, 'srcInteraction': 2, 'clientLang': self.ctx.language}
        return await self.get_signed(endpoint, params)

    async def upgrade_group_to_community(self, group_id: Union[str, int]) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/upgrade/community'
        params = {'grId': str(group_id), 'language': self.ctx.language}
        return await self.get_signed(endpoint, params)
qtz_group = GroupsAPI
