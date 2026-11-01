from dataclasses import dataclass, field
from typing import Any, Optional
from .enums import Gender

@dataclass
class UserProfile:
    user_id: str
    username: str = ''
    display_name: str = ''
    zalo_name: str = ''
    avatar: str = ''
    cover: str = ''
    gender: Gender = Gender.Male
    dob: int = 0
    sdob: str = ''
    status: str = ''
    phone_number: str = ''
    is_friend: bool = False
    is_blocked: bool = False
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def avatar_url(self) -> str:
        return self.avatar

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> 'UserProfile':
        g_val = data.get('gender', 0)
        try:
            gender_enum = Gender(g_val)
        except Exception:
            gender_enum = Gender.Male
        return cls(user_id=str(data.get('userId', '') or data.get('uid', '')), username=str(data.get('username', '')), display_name=str(data.get('displayName', '') or data.get('display_name', '') or data.get('dName', '')), zalo_name=str(data.get('zaloName', '') or data.get('zalo_name', '')), avatar=str(data.get('avatar', '')), cover=str(data.get('cover', '')), gender=gender_enum, dob=int(data.get('dob', 0)), sdob=str(data.get('sdob', '')), status=str(data.get('status', '')), phone_number=str(data.get('phoneNumber', '')), is_friend=bool(data.get('isFr', 0)), is_blocked=bool(data.get('isBlocked', 0)), raw=data)

@dataclass
class UserSetting:
    add_friend_via_contact: int = 1
    display_on_recommend_friend: int = 1
    add_friend_via_group: int = 1
    add_friend_via_qr: int = 1
    quick_message_status: int = 1
    show_online_status: bool = True
    accept_stranger_call: int = 1
    raw: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Optional[dict[str, Any]]) -> 'UserSetting':
        if not data or not isinstance(data, dict):
            return cls()
        return cls(add_friend_via_contact=int(data.get('add_friend_via_contact', 1)), display_on_recommend_friend=int(data.get('display_on_recommend_friend', 1)), add_friend_via_group=int(data.get('add_friend_via_group', 1)), add_friend_via_qr=int(data.get('add_friend_via_qr', 1)), quick_message_status=int(data.get('quick_message_status', 1)), show_online_status=bool(data.get('show_online_status', True)), accept_stranger_call=int(data.get('accept_stranger_call', 1)), raw=data)
QTZUser = UserProfile
User = UserProfile
