from dataclasses import dataclass, field
import os
from typing import Any, Optional, Union

@dataclass
class MediaMetadata:
    total_size: int = 0
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[int] = None
    file_name: str = ''
ImageMetadata = MediaMetadata

@dataclass
class InMemoryAttachment:
    data: bytes
    filename: str = 'blob'
    metadata: MediaMetadata = field(default_factory=MediaMetadata)

    @classmethod
    def from_bytes(cls, data: bytes, filename: str='blob') -> 'InMemoryAttachment':
        return cls(data=data, filename=filename, metadata=MediaMetadata(total_size=len(data), file_name=filename))

    @classmethod
    def from_file(cls, path: str) -> 'InMemoryAttachment':
        with open(path, 'rb') as f:
            data = f.read()
        fname = os.path.basename(path)
        return cls(data=data, filename=fname, metadata=MediaMetadata(total_size=len(data), file_name=fname))
Attachment = InMemoryAttachment
AttachmentSource = Union[str, InMemoryAttachment, dict[str, Any], bytes]
