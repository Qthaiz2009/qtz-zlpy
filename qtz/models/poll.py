from dataclasses import dataclass, field
from typing import Any, Optional

@dataclass
class PollOption:
    option_id: int
    content: str
    votes: int = 0
    voted: bool = False
    voters: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> 'PollOption':
        return cls(option_id=int(data.get('option_id', 0)), content=str(data.get('content', '')), votes=int(data.get('votes', 0)), voted=bool(data.get('voted', False)), voters=[str(v) for v in data.get('voters', [])])

@dataclass
class PollDetail:
    poll_id: int
    question: str
    creator: str = ''
    options: list[PollOption] = field(default_factory=list)
    joined: bool = False
    closed: bool = False
    allow_multi_choices: bool = False
    allow_add_new_option: bool = False
    is_anonymous: bool = False
    num_vote: int = 0
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def creator_id(self) -> str:
        return self.creator

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> 'PollDetail':
        raw_options = data.get('options') or []
        opts = [PollOption.from_dict(o) for o in raw_options if isinstance(o, dict)]
        return cls(poll_id=int(data.get('poll_id', 0)), question=str(data.get('question', '')), creator=str(data.get('creator', '')), options=opts, joined=bool(data.get('joined', False)), closed=bool(data.get('closed', False)), allow_multi_choices=bool(data.get('allow_multi_choices', False)), allow_add_new_option=bool(data.get('allow_add_new_option', False)), is_anonymous=bool(data.get('is_anonymous', False)), num_vote=int(data.get('num_vote', 0)), raw=data)
QTZPoll = PollDetail
Poll = PollDetail
