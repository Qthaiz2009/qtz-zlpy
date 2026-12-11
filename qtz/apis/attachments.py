import asyncio
import logging
import math
import os
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Union
from ..exceptions import ZaloApiError
from ..models.attachment import AttachmentSource, InMemoryAttachment
from ..models.enums import ThreadType
from ..utils import get_file_bytes, get_file_extension, get_file_size, get_image_metadata, get_md5_large_file, get_media_metadata
from .base import BaseAPI
logger = logging.getLogger('qtz.apis.attachments')
DEFAULT_CHUNK_SIZE = 100 * 1024 * 1024
DEFAULT_CONCURRENT_CHUNKS = 512
URL_TYPE = {'image': 'photo_original/upload', 'aac': 'voice/upload', 'video': 'asyncfile/upload', 'others': 'asyncfile/upload'}

class AttachmentsAPI(BaseAPI):

    async def upload_attachment(self, file_paths: Union[str, Path, AttachmentSource, List[Union[str, Path, AttachmentSource]]], thread_id: Optional[Union[str, int]]=None, thread_type: Union[ThreadType, int, str]=ThreadType.User, config_option: Optional[Dict[str, Any]]=None, **kwargs: Any) -> List[Dict[str, Any]]:
        target_paths = kwargs.get('filePaths', file_paths)
        target_thread_id = kwargs.get('threadId', thread_id)
        target_type = kwargs.get('type', thread_type)
        target_config = kwargs.get('configOption', config_option) or {}
        if target_paths is None:
            raise ZaloApiError('Missing filePaths')
        if not isinstance(target_paths, list):
            target_paths = [target_paths]
        if not target_paths:
            raise ZaloApiError('Missing filePaths')
        if not target_thread_id:
            raise ZaloApiError('Missing threadId')
        bot_id = self.ctx.uid
        default_upload_cloud = True if bot_id else False
        default_upload_cloud_voice = False
        is_upload_cloud = target_config.get('uploadCloud', target_config.get('upload_cloud', default_upload_cloud))
        is_cloud_voice = target_config.get('isCloudVoice', target_config.get('is_cloud_voice', default_upload_cloud_voice))
        setting_config = self.ctx.settings
        chunk_size = setting_config.get('features', {}).get('sharefile', {}).get('chunk_size_file') or DEFAULT_CHUNK_SIZE
        concurrent_chunks = setting_config.get('CHUNK_UPLOAD', DEFAULT_CONCURRENT_CHUNKS)
        results: List[Dict[str, Any]] = []

        async def process_file(source: Union[str, Path, AttachmentSource]) -> None:
            is_path = isinstance(source, (str, Path))
            if is_path:
                file_path_str = str(source)
                if not os.path.exists(file_path_str):
                    raise ZaloApiError('File not found')
                file_name = os.path.basename(file_path_str)
                ext_file = os.path.splitext(file_path_str)[1].lstrip('.').lower()
            elif isinstance(source, InMemoryAttachment):
                file_path_str = ''
                file_name = source.filename
                ext_file = os.path.splitext(file_name)[1].lstrip('.').lower()
            elif isinstance(source, bytes):
                file_path_str = ''
                file_name = 'file.bin'
                ext_file = 'bin'
            else:
                raise ZaloApiError('File not found')
            file_type_ = target_type
            thread_id_ = str(target_thread_id)
            is_voice_file = ext_file in ('mp3', 'aac', 'm4a')
            should_upload_cloud = is_cloud_voice if is_voice_file else is_upload_cloud
            if should_upload_cloud:
                file_type_ = ThreadType.User
                cloud_id = self.ctx.id_cloud or self.ctx.uid or ''
                thread_id_ = str(cloud_id)
            is_group_message = file_type_ == ThreadType.Group or str(file_type_) in ('1', '11', 'Group')
            service_url = f"{self.get_service_url('file', 'https://file3-wpa.chat.zalo.me')}/api"
            base_url = f"{service_url}/{('group' if is_group_message else 'message')}/"
            api_ver = str(self.ctx.api_version or 685)
            api_type = str(self.ctx.api_type or 30)
            if hasattr(self.ctx, 'options') and isinstance(self.ctx.options, dict):
                api_ver = str(self.ctx.options.get('apiVersion', api_ver))
                api_type = str(self.ctx.options.get('typeLogin', api_type))
            query = {'zpw_ver': api_ver, 'zpw_type': api_type, 'type': '11' if is_group_message else '2'}

            async def process_upload() -> None:
                client_id = int(time.time() * 1000)
                data_params: Dict[str, Any] = {'imei': self.ctx.imei, 'isE2EE': 0, 'jxl': 0, 'chunkId': -1, 'clientId': client_id, 'fileName': file_name}
                if is_group_message:
                    data_params['grid'] = thread_id_
                else:
                    data_params['toid'] = thread_id_
                if ext_file in ('jpg', 'jpeg', 'png', 'webp'):
                    image_data = get_media_metadata(source)
                    file_type = 'image'
                    file_data = {'fileName': file_name, 'totalSize': image_data.total_size, 'width': image_data.width, 'height': image_data.height}
                    total_size = image_data.total_size
                elif ext_file in ('mp3', 'aac', 'm4a'):
                    total_size = os.path.getsize(file_path_str) if is_path else len(get_file_bytes(source)[0])
                    file_type = 'aac'
                    file_data = {'fileName': file_name, 'totalSize': total_size}
                    data_params['fileType'] = 'aac'
                elif ext_file == 'mp4':
                    total_size = os.path.getsize(file_path_str) if is_path else len(get_file_bytes(source)[0])
                    file_type = 'video'
                    file_data = {'fileName': file_name, 'totalSize': total_size}
                else:
                    total_size = os.path.getsize(file_path_str) if is_path else len(get_file_bytes(source)[0])
                    file_type = 'others'
                    file_data = {'fileName': file_name, 'totalSize': total_size}
                total_chunk = max(1, math.ceil(total_size / chunk_size))
                data_params['totalChunk'] = total_chunk
                data_params['totalSize'] = total_size
                fd = None
                raw_bytes = None
                if is_path:
                    fd = open(file_path_str, 'rb')
                else:
                    raw_bytes, _, _ = get_file_bytes(source)
                try:
                    sem = asyncio.Semaphore(concurrent_chunks)

                    async def upload_single_chunk(i: int) -> Dict[str, Any]:
                        async with sem:
                            start = i * chunk_size
                            size = min(chunk_size, total_size - start)
                            if fd is not None:
                                fd.seek(start)
                                chunk_buffer = fd.read(size)
                            else:
                                chunk_buffer = (raw_bytes or b'')[start:start + size]
                            chunk_params = dict(data_params)
                            chunk_params['chunkId'] = i + 1
                            encrypted_params = self.encode_params(chunk_params)
                            if not encrypted_params:
                                raise ZaloApiError('Failed to encrypt message')
                            endpoint = URL_TYPE.get(file_type, 'asyncfile/upload')
                            req_url = self.make_url(base_url + endpoint, {**query, 'params': encrypted_params})
                            files = {'chunkContent': (file_name, chunk_buffer, 'application/octet-stream')}
                            resp = await self.http.post(req_url, files=files)
                            res_data = await self.http.resolve_response(resp)
                            return {'resData': res_data, 'chunkId': i + 1}
                    tasks = [upload_single_chunk(i) for i in range(total_chunk)]
                    chunk_results = await asyncio.gather(*tasks)
                    for item in chunk_results:
                        res_data = item.get('resData')
                        if not res_data or not isinstance(res_data, dict):
                            continue
                        file_id = res_data.get('fileId')
                        if file_id is not None and str(file_id) != '-1':
                            file_id_str = str(file_id)
                            loop = asyncio.get_running_loop()
                            fut = loop.create_future()
                            self.ctx.upload_callbacks.set(file_id_str, fut)
                            try:
                                ws_data = await asyncio.wait_for(fut, timeout=20.0)
                                if is_path:
                                    checksum = get_md5_large_file(file_path_str, chunk_size).get('data', '')
                                else:
                                    checksum = get_md5_large_file(source, chunk_size).get('data', '')
                                results.append({**file_data, **res_data, **ws_data, 'fileType': file_type, 'checksum': checksum})
                            except asyncio.TimeoutError:
                                self.ctx.upload_callbacks.delete(file_id_str)
                                results.append({**file_data, **res_data, 'fileType': file_type})
                        photo_id = res_data.get('photoId')
                        if photo_id and (res_data.get('finished') or res_data.get('normalUrl') or res_data.get('hdUrl')):
                            results.append({'fileType': file_type, 'width': file_data.get('width'), 'height': file_data.get('height'), 'totalSize': file_data.get('totalSize'), **res_data})
                finally:
                    if fd is not None:
                        fd.close()
            attempts = 0
            while attempts < 3:
                try:
                    await process_upload()
                    break
                except Exception as error:
                    attempts += 1
                    if attempts >= 3:
                        raise error
        await asyncio.gather(*(process_file(p) for p in target_paths))
        return results

    async def upload_product_photo(self, source: AttachmentSource) -> Dict[str, Any]:
        file_bytes, filename, total_size = get_file_bytes(source)
        base_file_url = self.get_service_url('file', 'https://file3-wpa.chat.zalo.me')
        url = f'{base_file_url}/api/product/upload/photo'
        toid = self.ctx.login_info.get('send2me_id') if self.ctx.login_info else self.ctx.uid
        params = {'totalChunk': 1, 'fileName': f'Base64_Img_Picker_{int(time.time() * 1000)}.jpg', 'clientId': int(time.time() * 1000), 'totalSize': total_size, 'imei': self.ctx.imei, 'chunkId': 1, 'toid': str(toid), 'featureId': 1}
        enc_params = self.encode_params(params)
        full_url = self.make_url(url, {'params': enc_params})
        files = {'chunkContent': (filename, file_bytes, 'application/octet-stream')}
        resp = await self.http.post(full_url, files=files)
        return await self.http.resolve_response(resp)
AttachmentsAPI.uploadAttachment = AttachmentsAPI.upload_attachment
AttachmentsAPI.uploadAttachments = AttachmentsAPI.upload_attachment
AttachmentsAPI.uploadProductPhoto = AttachmentsAPI.upload_product_photo
qtz_upload = AttachmentsAPI
