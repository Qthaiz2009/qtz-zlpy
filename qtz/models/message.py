from dataclasses import dataclass, field
from typing import Any, Optional, Union
from .enums import ThreadType, Urgency


def _to_int(value: Any, default: int = 0) -> int:
    try:
        if value is None or value == '':
            return default
        return int(value)
    except (TypeError, ValueError):
        return default

@dataclass
class AttachmentContent:
    title: str = ''
    description: str = ''
    href: str = ''
    thumb: str = ''
    childnumber: int = 0
    action: str = ''
    params: str = ''
    type: str = ''
    raw: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> 'AttachmentContent':
        if not isinstance(data, dict):
            return cls(raw={'value': data})
        return cls(title=data.get('title', ''), description=data.get('description', ''), href=data.get('href', ''), thumb=data.get('thumb', ''), childnumber=int(data.get('childnumber', 0)), action=data.get('action', ''), params=data.get('params', ''), type=data.get('type', ''), raw=data)

@dataclass
class QuoteMessage:
    owner_id: str = ''
    cli_msg_id: int = 0
    global_msg_id: int = 0
    cli_msg_type: int = 0
    ts: int = 0
    msg: str = ''
    attach: str = ''
    from_d: str = ''
    ttl: int = 0
    raw: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Optional[dict[str, Any]]) -> Optional['QuoteMessage']:
        if not data or not isinstance(data, dict):
            return None
        return cls(owner_id=str(data.get('ownerId', '')), cli_msg_id=_to_int(data.get('cliMsgId')), global_msg_id=_to_int(data.get('globalMsgId')), cli_msg_type=_to_int(data.get('cliMsgType')), ts=_to_int(data.get('ts')), msg=str(data.get('msg', '')), attach=str(data.get('attach', '')), from_d=str(data.get('fromD', '')), ttl=_to_int(data.get('ttl')), raw=data)

    def to_dict(self) -> dict[str, Any]:
        return {
            'ownerId': self.owner_id,
            'uidFrom': self.owner_id,
            'cliMsgId': self.cli_msg_id,
            'globalMsgId': self.global_msg_id,
            'msgId': self.global_msg_id,
            'cliMsgType': self.cli_msg_type,
            'msgType': self.cli_msg_type,
            'ts': self.ts,
            'msg': self.msg,
            'content': self.msg,
            'attach': self.attach,
            'fromD': self.from_d,
            'ttl': self.ttl,
            **(self.raw or {})
        }

@dataclass
class Mention:
    uid: str
    pos: int
    len: int
    type: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {'uid': self.uid, 'pos': self.pos, 'len': self.len, 'type': self.type}

@dataclass
class Message:
    msg_id: str
    cli_msg_id: str
    msg_type: str
    author_id: str
    thread_id: str
    thread_type: ThreadType
    content: Union[str, AttachmentContent, dict[str, Any]]
    d_name: str = ''
    timestamp: int = 0
    is_self: bool = False
    quote: Optional[QuoteMessage] = None
    mentions: list[Mention] = field(default_factory=list)
    raw_data: dict[str, Any] = field(default_factory=dict)

    @property
    def sender_id(self) -> str:
        return self.author_id

    @sender_id.setter
    def sender_id(self, value: str) -> None:
        self.author_id = value

    @property
    def author_name(self) -> str:
        return self.d_name

    @author_name.setter
    def author_name(self, value: str) -> None:
        self.d_name = value

    @property
    def is_group(self) -> bool:
        return self.thread_type == ThreadType.Group

    @property
    def text(self) -> str:
        if isinstance(self.content, str):
            return self.content
        if isinstance(self.content, AttachmentContent):
            return self.content.title or self.content.description or ''
        if isinstance(self.content, dict):
            return str(self.content.get('title') or self.content.get('params') or '')
        return ''

    def to_quote_dict(self) -> dict[str, Any]:
        base = dict(self.raw_data) if isinstance(self.raw_data, dict) else {}
        base['uidFrom'] = base.get('uidFrom') or self.author_id
        base['msgId'] = base.get('msgId') or self.msg_id
        base['cliMsgId'] = base.get('cliMsgId') or self.cli_msg_id
        base['msgType'] = base.get('msgType') or self.msg_type
        base['ts'] = base.get('ts') or self.timestamp
        if 'content' not in base:
            base['content'] = self.content if isinstance(self.content, (str, dict)) else self.text
        return base

@dataclass
class UserMessage(Message):

    def __init__(self, current_uid: str, data: dict[str, Any]):
        curr_uid_str = str(current_uid or '').strip()
        uid_from = str(data.get('uidFrom', '')).strip()
        target = str(data.get('idTo', '')).strip()
        is_self = (not uid_from) or (uid_from == '0') or (bool(curr_uid_str) and uid_from == curr_uid_str)
        author = curr_uid_str if (is_self and curr_uid_str) else uid_from
        thread_id = target if (is_self and target and target not in ('0', curr_uid_str)) else (target if is_self else author)
        raw_content = data.get('content')
        if isinstance(raw_content, dict) and 'title' in raw_content:
            content_obj = AttachmentContent.from_dict(raw_content)
        else:
            content_obj = raw_content if raw_content is not None else ''
        quote_obj = QuoteMessage.from_dict(data.get('quote'))
        d_name = str(data.get('dName') or data.get('displayName') or data.get('fromD') or data.get('senderName') or '')
        super().__init__(msg_id=str(data.get('msgId', '')), cli_msg_id=str(data.get('cliMsgId', '')), msg_type=str(data.get('msgType', '')), author_id=author, thread_id=thread_id, thread_type=ThreadType.User, content=content_obj, d_name=d_name, timestamp=int(data.get('ts', 0)), is_self=is_self, quote=quote_obj, mentions=[], raw_data=data)

@dataclass
class GroupMessage(Message):

    def __init__(self, current_uid: str, data: dict[str, Any]):
        curr_uid_str = str(current_uid or '').strip()
        uid_from = str(data.get('uidFrom', '')).strip()
        is_self = (not uid_from) or (uid_from == '0') or (bool(curr_uid_str) and uid_from == curr_uid_str)
        author = curr_uid_str if (is_self and curr_uid_str) else uid_from
        thread_id = str(data.get('idTo', ''))
        raw_content = data.get('content')
        if isinstance(raw_content, dict) and 'title' in raw_content:
            content_obj = AttachmentContent.from_dict(raw_content)
        else:
            content_obj = raw_content if raw_content is not None else ''
        quote_obj = QuoteMessage.from_dict(data.get('quote'))
        d_name = str(data.get('dName') or data.get('displayName') or data.get('fromD') or data.get('senderName') or '')
        mentions_list: list[Mention] = []
        for m in data.get('mentions') or []:
            if isinstance(m, dict):
                mentions_list.append(Mention(uid=str(m.get('uid', '')), pos=int(m.get('pos', 0)), len=int(m.get('len', 0)), type=int(m.get('type', 0))))
        super().__init__(msg_id=str(data.get('msgId', '')), cli_msg_id=str(data.get('cliMsgId', '')), msg_type=str(data.get('msgType', '')), author_id=author, thread_id=thread_id, thread_type=ThreadType.Group, content=content_obj, d_name=d_name, timestamp=int(data.get('ts', 0)), is_self=is_self, quote=quote_obj, mentions=mentions_list, raw_data=data)
QTZMessage = Message
QuoteData = QuoteMessage
MessageRecipient = dict
MessageResponse = dict
MultiMsgStyle = dict
