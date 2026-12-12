# qtz-zlpy

Standalone, high-performance Zalo API library for Python supporting both **async** and **sync** execution.

## Installation

```bash
not public in pip yet.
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

- Support 2 type of running code (sync/asyncio)
- Full support that can uoload large file(many type)
- High-concurrency chunk uploads with WebSocket callback resolution.
- Support many zalo method.
