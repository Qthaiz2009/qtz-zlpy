# qtz-zlpy

Standalone, high-performance Zalo API library for Python supporting both **async** and **sync** execution.

## Installation

```bash
pip install qtz-zlpy
```

## Quick Start

### Synchronous Usage

```python
import qtz

client = qtz.Client(
    secret_key="your_secret_key",
    uid="your_uid",
    imei="your_imei",
    cookie="your_cookie",
    sync=True
)

client.send_message("Chào bạn!", thread_id="123456789", thread_type=qtz.ThreadType.User)
```

### Asynchronous Usage

```python
import asyncio
import qtz

async def main():
    client = qtz.Client(
        secret_key="your_secret_key",
        uid="your_uid",
        imei="your_imei",
        cookie="your_cookie",
        sync=False
    )
    
    await client.send_message("Chào bạn từ async!", thread_id="123456789", thread_type=qtz.ThreadType.User)

asyncio.run(main())
```

### Attachment Upload (Chunking & Cloud Upload)

```python
results = client.upload_attachment("path/to/image.png", thread_id="123456789", thread_type=qtz.ThreadType.User)
```

## Features

- Seamless dual Async & Sync APIs (`Client(sync=True/False)`, `Zalo`, `SyncZalo`, `ZaloAPI`, `SyncZaloAPI`).
- Full support for 100MB chunked attachment uploads (images, voice AAC/MP3, video, documents).
- High-concurrency chunk uploads with WebSocket callback resolution.
- Group and Direct message support, reactions, stickers, polls, boards, user info.
- Modern, strictly lowercase `qtz` import namespace.
