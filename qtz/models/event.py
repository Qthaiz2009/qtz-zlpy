from dataclasses import dataclass, field
from typing import Any, Optional, Union
from .enums import FriendEventType, GroupEventType, Reactions, ThreadType

@dataclass
class ReactionEvent:
    thread_id: str
    author_id: str
    icon: Reactions
    target_msg_id: str
    target_cli_msg_id: str
    is_group: bool
    is_self: bool = False
    raw_data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, current_uid: str, data: dict[str, Any], is_group: bool) -> 'ReactionEvent':
        author = str(data.get('uidFrom', ''))
        is_self = author == current_uid
        thread_id = str(data.get('idTo', '')) if is_group else data.get('idTo') if is_self else author
        content = data.get('content', {})
        r_icon = Reactions(content.get('rIcon', '')) if content.get('rIcon') in Reactions._value2member_map_ else Reactions.NONE
        r_msgs = content.get('rMsg') or []
        target_msg_id = ''
        target_cli_msg_id = ''
        if r_msgs and isinstance(r_msgs[0], dict):
            target_msg_id = str(r_msgs[0].get('gMsgID', ''))
            target_cli_msg_id = str(r_msgs[0].get('cMsgID', ''))
        return cls(thread_id=str(thread_id), author_id=author, icon=r_icon, target_msg_id=target_msg_id, target_cli_msg_id=target_cli_msg_id, is_group=is_group, is_self=is_self, raw_data=data)

@dataclass
class UndoEvent:
    thread_id: str
    author_id: str
    msg_id: str
    cli_msg_id: str
    is_group: bool
    is_self: bool = False
    raw_data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, current_uid: str, data: dict[str, Any], is_group: bool) -> 'UndoEvent':
        author = str(data.get('uidFrom', ''))
        is_self = author == current_uid
        thread_id = str(data.get('idTo', '')) if is_group else data.get('idTo') if is_self else author
        return cls(thread_id=str(thread_id), author_id=author, msg_id=str(data.get('msgId', '')), cli_msg_id=str(data.get('cliMsgId', '')), is_group=is_group, is_self=is_self, raw_data=data)

@dataclass
class TypingEvent:
    thread_id: str
    author_id: str
    thread_type: ThreadType
    is_pc: bool = False
    raw_data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_user(cls, data: dict[str, Any]) -> 'TypingEvent':
        uid = str(data.get('uid', ''))
        return cls(thread_id=uid, author_id=uid, thread_type=ThreadType.User, is_pc=bool(data.get('isPC', 0)), raw_data=data)

    @classmethod
    def from_group(cls, data: dict[str, Any]) -> 'TypingEvent':
        uid = str(data.get('uid', ''))
        gid = str(data.get('gid', ''))
        return cls(thread_id=gid, author_id=uid, thread_type=ThreadType.Group, is_pc=bool(data.get('isPC', 0)), raw_data=data)

@dataclass
class SeenEvent:
    thread_id: str
    thread_type: ThreadType
    msg_id: str
    seen_uids: list[str] = field(default_factory=list)
    raw_data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_user(cls, data: dict[str, Any]) -> 'SeenEvent':
        tid = str(data.get('idTo', ''))
        return cls(thread_id=tid, thread_type=ThreadType.User, msg_id=str(data.get('msgId', '')), seen_uids=[tid], raw_data=data)

    @classmethod
    def from_group(cls, data: dict[str, Any]) -> 'SeenEvent':
        gid = str(data.get('groupId', ''))
        return cls(thread_id=gid, thread_type=ThreadType.Group, msg_id=str(data.get('msgId', '')), seen_uids=[str(u) for u in data.get('seenUids', [])], raw_data=data)

@dataclass
class DeliveredEvent:
    thread_id: str
    thread_type: ThreadType
    msg_id: str
    delivered_uids: list[str] = field(default_factory=list)
    raw_data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any], is_group: bool) -> 'DeliveredEvent':
        gid = str(data.get('groupId', '')) if is_group else ''
        return cls(thread_id=gid, thread_type=ThreadType.Group if is_group else ThreadType.User, msg_id=str(data.get('msgId', '')), delivered_uids=[str(u) for u in data.get('deliveredUids', [])], raw_data=data)

@dataclass
class GroupEvent:
    type: GroupEventType
    thread_id: str
    actor_id: str
    action: str
    is_self: bool = False
    data: Any = None
    raw_data: dict[str, Any] = field(default_factory=dict)

@dataclass
class FriendEvent:
    type: FriendEventType
    thread_id: str
    is_self: bool = False
    data: Any = None
    raw_data: dict[str, Any] = field(default_factory=dict)
QTZEvent = Union[ReactionEvent, UndoEvent, TypingEvent, SeenEvent, DeliveredEvent, GroupEvent, FriendEvent]
