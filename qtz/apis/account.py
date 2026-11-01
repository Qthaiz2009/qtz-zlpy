import io
import json
import logging
import os
import time
from typing import Any, Dict, Optional, Union
from ..exceptions import ZaloApiError
from ..models.attachment import Attachment
from ..utils import get_image_metadata
from .base import BaseAPI
logger = logging.getLogger('qtz.apis.account')

class AccountAPI(BaseAPI):

    async def fetch_account_info(self) -> Dict[str, Any]:
        base_profile = self.get_service_url('profile', 'https://tt-profile-wpa.chat.zalo.me')
        endpoint = f'{base_profile}/api/social/profile/me-v2'
        return await self.get_signed(endpoint, {})

    async def change_account_avatar(self, avatar_source: Union[str, bytes, Attachment]) -> Dict[str, Any]:
        if isinstance(avatar_source, str):
            if not os.path.exists(avatar_source):
                raise ZaloApiError(f'Tệp không tồn tại: {avatar_source}')
            with open(avatar_source, 'rb') as f:
                data = f.read()
            filename = os.path.basename(avatar_source)
        elif isinstance(avatar_source, bytes):
            data = avatar_source
            filename = 'blob'
        elif isinstance(avatar_source, Attachment):
            data = avatar_source.data or b''
            filename = avatar_source.filename or 'blob'
        else:
            raise ZaloApiError('Nguồn ảnh đại diện không hợp lệ')
        meta = get_image_metadata(data)
        file_size = meta.total_size or len(data)
        width = meta.width or 1080
        height = meta.height or 1080
        now_str = time.strftime('%H:%M %d/%m/%Y')
        params = {'avatarSize': 120, 'clientId': f'{self.ctx.uid}{now_str}', 'language': self.ctx.language, 'metaData': json.dumps({'origin': {'width': width, 'height': height}, 'processed': {'width': width, 'height': height, 'size': file_size}}, separators=(',', ':'))}
        enc_params = self.encode_params(params)
        base_file = self.get_service_url('file', 'https://tt-files-wpa.chat.zalo.me')
        endpoint = f'{base_file}/api/profile/upavatar'
        full_url = self.make_url(endpoint, {'params': enc_params})
        files = {'fileContent': (filename or 'blob', data, 'image/jpeg')}
        resp = await self.http.post(full_url, files=files)
        return await self.http.resolve_response(resp)
qtz_account = AccountAPI
