from dataclasses import dataclass, field
from typing import Any, Optional

@dataclass
class StickerDetail:
    id: int
    cate_id: int = 0
    type: int = 0
    text: str = ''
    uri: str = ''
    sticker_url: str = ''
    sticker_sprite_url: str = ''
    sticker_webp_url: Optional[str] = None
    total_frames: int = 0
    duration: int = 0
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def category_id(self) -> int:
        return self.cate_id

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> 'StickerDetail':
        return cls(id=int(data.get('id', 0)), cate_id=int(data.get('cateId', 0)), type=int(data.get('type', 0)), text=str(data.get('text', '')), uri=str(data.get('uri', '')), sticker_url=str(data.get('stickerUrl', '')), sticker_sprite_url=str(data.get('stickerSpriteUrl', '')), sticker_webp_url=data.get('stickerWebpUrl'), total_frames=int(data.get('totalFrames', 0)), duration=int(data.get('duration', 0)), raw=data)

@dataclass
class StickerCategory:
    cate_id: int
    name: str
    icon_url: str
    stickers: list[StickerDetail] = field(default_factory=list)
QTZSticker = StickerDetail
Sticker = StickerDetail
