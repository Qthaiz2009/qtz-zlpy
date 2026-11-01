from dataclasses import dataclass, field
from typing import Any, Optional
from .enums import GroupTopicType, GroupType

@dataclass
class GroupSetting:
    block_name: int = 0
    sign_admin_msg: int = 0
    add_member_only: int = 0
    set_topic_only: int = 0
    enable_msg_history: int = 1
    join_appr: int = 0
    lock_create_post: int = 0
    lock_create_poll: int = 0
    lock_send_msg: int = 0
    lock_view_member: int = 0
    bann_feature: int = 0
    dirty_media: int = 0
    ban_duration: int = 0
    raw: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Optional[dict[str, Any]]) -> 'GroupSetting':
        if not data or not isinstance(data, dict):
            return cls()
        return cls(block_name=int(data.get('blockName', 0)), sign_admin_msg=int(data.get('signAdminMsg', 0)), add_member_only=int(data.get('addMemberOnly', 0)), set_topic_only=int(data.get('setTopicOnly', 0)), enable_msg_history=int(data.get('enableMsgHistory', 1)), join_appr=int(data.get('joinAppr', 0)), lock_create_post=int(data.get('lockCreatePost', 0)), lock_create_poll=int(data.get('lockCreatePoll', 0)), lock_send_msg=int(data.get('lockSendMsg', 0)), lock_view_member=int(data.get('lockViewMember', 0)), bann_feature=int(data.get('bannFeature', 0)), dirty_media=int(data.get('dirtyMedia', 0)), ban_duration=int(data.get('banDuration', 0)), raw=data)

@dataclass
class GroupTopic:
    id: str
    type: GroupTopicType
    color: int
    emoji: str
    start_time: int
    duration: int
    params: dict[str, Any]
    creator_id: str
    create_time: int
    editor_id: str
    edit_time: int
    repeat: int
    action: int
    raw: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Optional[dict[str, Any]]) -> Optional['GroupTopic']:
        if not data or not isinstance(data, dict):
            return None
        return cls(id=str(data.get('id', '')), type=GroupTopicType(data.get('type', 0)), color=int(data.get('color', 0)), emoji=str(data.get('emoji', '')), start_time=int(data.get('startTime', 0)), duration=int(data.get('duration', 0)), params=data.get('params') or {}, creator_id=str(data.get('creatorId', '')), create_time=int(data.get('createTime', 0)), editor_id=str(data.get('editorId', '')), edit_time=int(data.get('editTime', 0)), repeat=int(data.get('repeat', 0)), action=int(data.get('action', 0)), raw=data)

@dataclass
class GroupMember:
    id: str
    display_name: str
    zalo_name: str
    avatar: str
    account_status: int = 0
    role_type: int = 0

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> 'GroupMember':
        return cls(id=str(data.get('id', '')), display_name=str(data.get('dName', '')), zalo_name=str(data.get('zaloName', '')), avatar=str(data.get('avatar', '')), account_status=int(data.get('accountStatus', 0)), role_type=int(data.get('type', 0)))

@dataclass
class GroupInfo:
    group_id: str
    name: str = ''
    description: str = ''
    type: GroupType = GroupType.Default
    creator_id: str = ''
    total_member: int = 0
    admin_ids: list[str] = field(default_factory=list)
    members: list[GroupMember] = field(default_factory=list)
    setting: Optional[GroupSetting] = None
    avatar: str = ''
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def total_members(self) -> int:
        return self.total_member

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> 'GroupInfo':
        raw_members = data.get('currentMems') or data.get('members') or []
        members_list = [GroupMember.from_dict(m) for m in raw_members if isinstance(m, dict)]
        admins = [str(a) for a in data.get('adminIds') or []]
        return cls(group_id=str(data.get('groupId', '') or data.get('grid', '')), name=str(data.get('name', '') or data.get('groupName', '')), description=str(data.get('desc', '')), type=GroupType(data.get('type', 1)), creator_id=str(data.get('creatorId', '')), total_member=int(data.get('totalMember', len(members_list))), admin_ids=admins, members=members_list, setting=GroupSetting.from_dict(data.get('setting')), avatar=str(data.get('avt', '') or data.get('avatar', '')), raw=data)
QTZGroup = GroupInfo
Group = GroupInfo
GroupSettings = GroupSetting
