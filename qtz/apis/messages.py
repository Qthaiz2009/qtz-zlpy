import json
import logging
import time
from typing import Any, Dict, List, Optional, Union
from ..exceptions import ZaloApiError
from ..models.attachment import AttachmentSource
from ..models.enums import TextStyle, ThreadType, Urgency
from ..models.message import GroupMessage, Mention, QuoteMessage
from ..utils import get_client_message_type, get_file_extension, remove_none_keys
from .base import BaseAPI
logger = logging.getLogger('qtz.apis.messages')

def _extract_qdict(quote: Any) -> Dict[str, Any]:
    if not quote:
        return {}
    if hasattr(quote, 'to_quote_dict'):
        return quote.to_quote_dict()
    if hasattr(quote, 'to_dict'):
        return quote.to_dict()
    if isinstance(quote, dict):
        return quote
    raw = getattr(quote, 'raw_data', None)
    if isinstance(raw, dict):
        res = dict(raw)
        res['uidFrom'] = res.get('uidFrom') or getattr(quote, 'author_id', '')
        res['msgId'] = res.get('msgId') or getattr(quote, 'msg_id', '')
        res['cliMsgId'] = res.get('cliMsgId') or getattr(quote, 'cli_msg_id', '')
        res['msgType'] = res.get('msgType') or getattr(quote, 'msg_type', '')
        res['ts'] = res.get('ts') or getattr(quote, 'timestamp', 0)
        if 'content' not in res:
            res['content'] = getattr(quote, 'content', '') or getattr(quote, 'text', '')
        return res
    return {}

def _prepare_qmsg_attach(quote: Any) -> Dict[str, Any]:
    q_dict = _extract_qdict(quote)
    content = q_dict.get('content')
    if isinstance(content, str):
        return q_dict.get('propertyExt', {})
    if q_dict.get('msgType') == 'chat.todo':
        return {'properties': {'color': 0, 'size': 0, 'type': 0, 'subType': 0, 'ext': '{"shouldParseLinkOrContact":0}'}}
    if isinstance(content, dict):
        res = dict(content)
        res['thumbUrl'] = content.get('thumb')
        res['oriUrl'] = content.get('href')
        res['normalUrl'] = content.get('href')
        return res
    return {}

def _prepare_qmsg(quote: Any) -> str:
    q_dict = _extract_qdict(quote)
    content = q_dict.get('content')
    if q_dict.get('msgType') == 'chat.todo' and isinstance(content, dict):
        params_str = content.get('params')
        if isinstance(params_str, str):
            try:
                parsed = json.loads(params_str)
                return parsed.get('item', {}).get('content', '')
            except Exception:
                pass
    return ''

class MessagesAPI(BaseAPI):

    def __init__(self, ctx: Any, http: Any, service_map: Optional[Dict[str, list[str]]]=None, attachments_api: Optional[Any]=None):
        super().__init__(ctx, http, service_map)
        self.attachments_api = attachments_api

    def _handle_mentions(self, thread_type: ThreadType, msg: str, mentions: Optional[List[Union[Mention, Dict[str, Any]]]]) -> List[Dict[str, Any]]:
        if thread_type != ThreadType.Group or not mentions:
            return []
        final_mentions = []
        total_len = 0
        for m in mentions:
            m_dict = m.to_dict() if isinstance(m, Mention) else m
            pos = m_dict.get('pos', 0)
            uid = str(m_dict.get('uid', ''))
            length = m_dict.get('len', 0)
            if pos >= 0 and uid and (length > 0):
                total_len += length
                final_mentions.append({'pos': pos, 'uid': uid, 'len': length, 'type': 1 if uid == '-1' else 0})
        if total_len > len(msg):
            raise ZaloApiError('Tổng độ dài mention vượt quá độ dài tin nhắn')
        return final_mentions

    def _handle_styles(self, params: Dict[str, Any], styles: Optional[List[Dict[str, Any]]]) -> None:
        if not styles:
            return
        formatted_styles = []
        for s in styles:
            st = s.get('st')
            if hasattr(TextStyle, 'Indent') and st == TextStyle.Indent:
                indent_size = s.get('indent_size', 1)
                st = f'ind_{indent_size}0'
            item = {'start': s.get('start', 0), 'len': s.get('len', 0), 'st': st}
            formatted_styles.append(item)
        params['textProperties'] = json.dumps({'styles': formatted_styles, 'ver': 0}, separators=(',', ':'))

    def _handle_urgency(self, params: Dict[str, Any], urgency: Optional[Urgency]) -> None:
        if urgency in (Urgency.Important, Urgency.Urgent):
            params['metaData'] = {'urgency': int(urgency)}

    async def send_message(self, msg: Optional[str]=None, thread_id: Union[str, int]='', thread_type: ThreadType=ThreadType.User, attachments: Optional[Union[AttachmentSource, List[AttachmentSource]]]=None, mentions: Optional[List[Union[Mention, Dict[str, Any]]]]=None, quote: Optional[Union[QuoteMessage, Dict[str, Any]]]=None, styles: Optional[List[Dict[str, Any]]]=None, urgency: Optional[Urgency]=None, ttl: int=0) -> Any:
        thread_id_str = str(thread_id)
        is_group = thread_type == ThreadType.Group
        if attachments:
            if not self.attachments_api:
                from .attachments import AttachmentsAPI
                self.attachments_api = AttachmentsAPI(self.ctx, self.http, self.service_map)
            sources_list = attachments if isinstance(attachments, list) else [attachments]
            uploaded = await self.attachments_api.upload_attachment(sources_list, thread_id_str, thread_type)
            results = []
            base_file_url = self.get_service_url('file', 'https://file3-wpa.chat.zalo.me')
            group_layout_id = str(int(time.time() * 1000))
            is_multi_file = len(uploaded) > 1
            for idx, item in enumerate(uploaded):
                file_type = item.get('fileType')
                if file_type == 'image':
                    params: Dict[str, Any] = {'photoId': item.get('photoId'), 'clientId': str(int(time.time() * 1000) + idx), 'desc': msg or '', 'width': item.get('width', 0), 'height': item.get('height', 0), 'rawUrl': item.get('normalUrl'), 'hdUrl': item.get('hdUrl'), 'thumbUrl': item.get('thumbUrl'), 'hdSize': str(item.get('hdSize', 0)), 'zsource': -1, 'ttl': ttl, 'jcp': '{"convertible":"jxl", "is_original": 1}'}
                    if is_group:
                        params['grid'] = thread_id_str
                        params['oriUrl'] = item.get('normalUrl')
                    else:
                        params['toid'] = thread_id_str
                        params['normalUrl'] = item.get('normalUrl')
                    if is_multi_file:
                        params['groupLayoutId'] = group_layout_id
                        params['isGroupLayout'] = 1
                        params['idInGroup'] = idx
                        params['totalItemInGroup'] = len(uploaded)
                        params['extMsgProp'] = json.dumps({'groupMediaMsg': {'groupLayoutId': group_layout_id}})
                    post_endpoint = f'{base_file_url}/api/group/photo_original/send' if is_group else f'{base_file_url}/api/message/photo_original/send'
                else:
                    params = {'fileId': item.get('fileId'), 'checksum': item.get('checksum'), 'checksumSha': '', 'extention': get_file_extension(item.get('fileName', '')), 'totalSize': item.get('totalSize', 0), 'fileName': item.get('fileName'), 'clientId': item.get('clientFileId') or str(int(time.time() * 1000)), 'fType': 1, 'fileCount': 0, 'fdata': '{}', 'fileUrl': item.get('fileUrl'), 'zsource': -1, 'ttl': ttl}
                    if is_group:
                        params['grid'] = thread_id_str
                    else:
                        params['toid'] = thread_id_str
                    post_endpoint = f'{base_file_url}/api/group/asyncfile/msg' if is_group else f'{base_file_url}/api/message/asyncfile/msg'
                self._handle_urgency(params, urgency)
                res = await self.post_encrypted(post_endpoint, remove_none_keys(params))
                results.append(res)
            return results[0] if len(results) == 1 else results
        if not msg:
            raise ZaloApiError('Nội dung tin nhắn không được để trống')
        final_mentions = self._handle_mentions(thread_type, msg, mentions)
        base_chat_url = self.get_service_url('chat', 'https://chat3-wpa.chat.zalo.me')
        base_group_url = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        params = {'message': msg, 'clientId': int(time.time() * 1000), 'ttl': ttl}
        if is_group:
            params['grid'] = thread_id_str
            params['visibility'] = 0
            if final_mentions:
                params['mentionInfo'] = json.dumps(final_mentions, separators=(',', ':'))
        else:
            params['toid'] = thread_id_str
            params['imei'] = self.ctx.imei
        if quote:
            q_dict = _extract_qdict(quote)
            params['qmsgOwner'] = q_dict.get('uidFrom') or q_dict.get('ownerId')
            params['qmsgId'] = q_dict.get('msgId') or q_dict.get('globalMsgId')
            params['qmsgCliId'] = q_dict.get('cliMsgId')
            params['qmsgType'] = get_client_message_type(str(q_dict.get('msgType') or q_dict.get('cliMsgType') or 'webchat'))
            params['qmsgTs'] = q_dict.get('ts')
            params['qmsgTTL'] = q_dict.get('ttl', 0)
            content = q_dict.get('content') or q_dict.get('msg')
            params['qmsg'] = content if isinstance(content, str) else _prepare_qmsg(quote)
            if is_group:
                params['qmsgAttach'] = json.dumps(_prepare_qmsg_attach(quote), separators=(',', ':'))
            target_url = f'{base_group_url}/api/group/quote' if is_group else f'{base_chat_url}/api/message/quote'
        elif is_group:
            sub_path = 'mention' if final_mentions else 'sendmsg'
            target_url = f'{base_group_url}/api/group/{sub_path}'
        else:
            target_url = f'{base_chat_url}/api/message/sms'
        self._handle_styles(params, styles)
        self._handle_urgency(params, urgency)
        clean_params = remove_none_keys(params)
        return await self.post_encrypted(target_url, clean_params, query_params={'nretry': 0})

    async def parse_link(self, link: str) -> Dict[str, Any]:
        base_file_url = self.get_service_url('file', 'https://file3-wpa.chat.zalo.me')
        url = f'{base_file_url}/api/message/parselink'
        params = {'link': link, 'version': 1, 'imei': self.ctx.imei}
        enc_params = self.encode_params(params)
        full_url = self.make_url(url, {'params': enc_params})
        resp = await self.http.get(full_url)
        return await self.http.resolve_response(resp)

    async def send_link(self, link: str, thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User, msg: Optional[str]=None, ttl: int=0) -> Dict[str, Any]:
        preview_data = await self.parse_link(link)
        p_data = preview_data.get('data', preview_data)
        thread_id_str = str(thread_id)
        is_group = thread_type == ThreadType.Group
        text_msg = msg.strip() if msg and msg.strip() else link
        if link not in text_msg:
            text_msg = f'{text_msg} {link}'
        params: Dict[str, Any] = {'msg': text_msg, 'href': p_data.get('href', link), 'src': p_data.get('src', ''), 'title': p_data.get('title', ''), 'desc': p_data.get('desc', ''), 'thumb': p_data.get('thumb', ''), 'type': 2, 'media': json.dumps(p_data.get('media', {}), separators=(',', ':')), 'ttl': ttl, 'clientId': int(time.time() * 1000)}
        base_chat = self.get_service_url('chat', 'https://chat3-wpa.chat.zalo.me')
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        if is_group:
            params['grid'] = thread_id_str
            params['imei'] = self.ctx.imei
            endpoint = f'{base_group}/api/group/sendlink'
        else:
            params['toId'] = thread_id_str
            params['mentionInfo'] = ''
            endpoint = f'{base_chat}/api/message/link'
        return await self.post_encrypted(endpoint, params, query_params={'nretry': 0})

    async def get_qr(self, user_ids: Union[str, List[str]]) -> Dict[str, Any]:
        fids = [user_ids] if isinstance(user_ids, str) else user_ids
        base_friend = self.get_service_url('friend', 'https://friend3-wpa.chat.zalo.me')
        endpoint = f'{base_friend}/api/friend/mget-qr'
        return await self.post_encrypted(endpoint, {'fids': fids})

    async def send_card(self, user_id: Union[str, int], thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User, phone_number: Optional[str]=None, ttl: int=0) -> Dict[str, Any]:
        target_uid = str(user_id)
        thread_id_str = str(thread_id)
        is_group = thread_type == ThreadType.Group
        qr_res = await self.get_qr(target_uid)
        qr_map = qr_res.get('data', qr_res) if isinstance(qr_res, dict) else {}
        qr_url = qr_map.get(target_uid, '')
        msg_info = {'contactUid': target_uid, 'qrCodeUrl': qr_url}
        if phone_number:
            msg_info['phone'] = phone_number
        params: Dict[str, Any] = {'ttl': ttl, 'msgType': 6, 'clientId': str(int(time.time() * 1000)), 'msgInfo': json.dumps(msg_info, separators=(',', ':'))}
        base_file = self.get_service_url('file', 'https://file3-wpa.chat.zalo.me')
        if is_group:
            params['visibility'] = 0
            params['grid'] = thread_id_str
            endpoint = f'{base_file}/api/group/forward'
        else:
            params['toId'] = thread_id_str
            params['imei'] = self.ctx.imei
            endpoint = f'{base_file}/api/message/forward'
        return await self.post_encrypted(endpoint, params)

    async def send_bank_card(self, bin_bank: str, num_acc_bank: str, thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User, name_acc_bank: str='---') -> Dict[str, Any]:
        base_zimsg = self.get_service_url('zimsg', 'https://zimsg-wpa.chat.zalo.me')
        endpoint = f'{base_zimsg}/api/transfer/card'
        now_ms = int(time.time() * 1000)
        params = {'binBank': bin_bank, 'numAccBank': num_acc_bank, 'nameAccBank': name_acc_bank.upper(), 'cliMsgId': str(now_ms), 'tsMsg': now_ms, 'destUid': str(thread_id), 'destType': 1 if thread_type == ThreadType.Group else 0}
        return await self.post_encrypted(endpoint, params)

    async def send_voice(self, voice_url: str, thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User, ttl: int=0) -> Dict[str, Any]:
        thread_id_str = str(thread_id)
        is_group = thread_type == ThreadType.Group
        now_ms = str(int(time.time() * 1000))
        file_size = 0
        try:
            head_resp = await self.http.request(voice_url, method='HEAD', raw=True)
            file_size = int(head_resp.headers.get('content-length', 0))
        except Exception:
            pass
        msg_info = {'voiceUrl': voice_url, 'm4aUrl': voice_url, 'fileSize': file_size}
        params: Dict[str, Any] = {'ttl': ttl, 'zsource': -1, 'msgType': 3, 'clientId': now_ms, 'msgInfo': json.dumps(msg_info, separators=(',', ':')), 'imei': self.ctx.imei}
        base_file = self.get_service_url('file', 'https://file3-wpa.chat.zalo.me')
        if is_group:
            params['grid'] = thread_id_str
            params['visibility'] = 0
            endpoint = f'{base_file}/api/group/forward'
        else:
            params['toId'] = thread_id_str
            endpoint = f'{base_file}/api/message/forward'
        return await self.post_encrypted(endpoint, params)

    async def send_video(self, video_url: str, thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User, thumbnail_url: str='', duration: int=0, width: int=1280, height: int=720, msg: str='', ttl: int=0) -> Dict[str, Any]:
        thread_id_str = str(thread_id)
        is_group = thread_type == ThreadType.Group
        now_ms = str(int(time.time() * 1000))
        file_size = 0
        try:
            head_resp = await self.http.request(video_url, method='HEAD', raw=True)
            file_size = int(head_resp.headers.get('content-length', 0))
        except Exception:
            pass
        msg_info = {'videoUrl': video_url, 'thumbUrl': thumbnail_url, 'duration': duration, 'width': width, 'height': height, 'fileSize': file_size, 'properties': {'color': -1, 'size': -1, 'type': 1003, 'subType': 0, 'ext': {'sSrcType': -1, 'sSrcStr': '', 'msg_warning_type': 0}}, 'title': msg}
        params: Dict[str, Any] = {'clientId': now_ms, 'ttl': ttl, 'zsource': 704, 'msgType': 5, 'msgInfo': json.dumps(msg_info, separators=(',', ':')), 'imei': self.ctx.imei}
        base_file = self.get_service_url('file', 'https://file3-wpa.chat.zalo.me')
        if is_group:
            params['grid'] = thread_id_str
            params['visibility'] = 0
            endpoint = f'{base_file}/api/group/forward'
        else:
            params['toId'] = thread_id_str
            endpoint = f'{base_file}/api/message/forward'
        return await self.post_encrypted(endpoint, params)

    async def undo(self, msg_id: Union[str, int], cli_msg_id: Union[str, int], thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User) -> Dict[str, Any]:
        thread_id_str = str(thread_id)
        is_group = thread_type == ThreadType.Group
        params: Dict[str, Any] = {'msgId': str(msg_id), 'clientId': int(time.time() * 1000), 'cliMsgIdUndo': str(cli_msg_id)}
        base_chat = self.get_service_url('chat', 'https://chat3-wpa.chat.zalo.me')
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        if is_group:
            params['grid'] = thread_id_str
            params['visibility'] = 0
            params['imei'] = self.ctx.imei
            endpoint = f'{base_group}/api/group/undomsg'
        else:
            params['toid'] = thread_id_str
            endpoint = f'{base_chat}/api/message/undo'
        return await self.post_encrypted(endpoint, params)

    async def delete_message(self, msg_id: Union[str, int], cli_msg_id: Union[str, int], thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User, owner_id: Optional[Union[str, int]]=None, only_me: bool=True) -> Dict[str, Any]:
        thread_id_str = str(thread_id)
        is_group = thread_type == ThreadType.Group
        owner = str(owner_id or self.ctx.uid)
        params: Dict[str, Any] = {'cliMsgId': int(time.time() * 1000), 'msgs': [{'cliMsgId': str(cli_msg_id), 'globalMsgId': str(msg_id), 'ownerId': owner, 'destId': thread_id_str}], 'onlyMe': 1 if only_me else 0}
        base_chat = self.get_service_url('chat', 'https://chat3-wpa.chat.zalo.me')
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        if is_group:
            params['grid'] = thread_id_str
            endpoint = f'{base_group}/api/group/deletemsg'
        else:
            params['toid'] = thread_id_str
            params['imei'] = self.ctx.imei
            endpoint = f'{base_chat}/api/message/delete'
        return await self.post_encrypted(endpoint, params)

    async def forward_message(self, message: str, thread_ids: Union[str, List[Union[str, int]]], thread_type: ThreadType=ThreadType.User, reference: Optional[Dict[str, Any]]=None, ttl: int=0) -> Dict[str, Any]:
        t_ids = [str(t) for t in (thread_ids if isinstance(thread_ids, list) else [thread_ids])]
        is_group = thread_type == ThreadType.Group
        now_ms = str(int(time.time() * 1000))
        msg_info: Dict[str, Any] = {'message': message}
        if reference:
            msg_info['reference'] = json.dumps({'type': 3, 'data': json.dumps(reference, separators=(',', ':'))})
        decor_log = None
        if reference:
            decor_log = {'fw': {'pmsg': {'st': 1, 'ts': reference.get('ts'), 'id': reference.get('id')}, 'rmsg': {'st': 1, 'ts': reference.get('ts'), 'id': reference.get('id')}, 'fwLvl': reference.get('fwLvl')}}
        base_file = self.get_service_url('file', 'https://file3-wpa.chat.zalo.me')
        if is_group:
            params: Dict[str, Any] = {'grid': t_ids[0], 'visibility': 0, 'imei': self.ctx.imei, 'ttl': ttl, 'msgType': '1', 'clientId': now_ms, 'msgInfo': json.dumps(msg_info, separators=(',', ':')), 'decorLog': json.dumps(decorLog) if decorLog else None}
            endpoint = f'{base_file}/api/group/mforward'
        else:
            params = {'toIds': [{'clientId': now_ms, 'toUid': uid, 'ttl': ttl} for uid in t_ids], 'imei': self.ctx.imei, 'ttl': ttl, 'msgType': '1', 'totalIds': len(t_ids), 'msgInfo': json.dumps(msg_info, separators=(',', ':')), 'decorLog': json.dumps(decorLog) if decorLog else None}
            endpoint = f'{base_file}/api/message/mforward'
        return await self.post_encrypted(endpoint, remove_none_keys(params))

    async def get_group_chat_history(self, group_id: Union[str, int], count: int=50) -> Dict[str, Any]:
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        endpoint = f'{base_group}/api/group/history'
        params = {'grid': str(group_id), 'count': count}
        enc_params = self.encode_params(params)
        full_url = self.make_url(endpoint, {'params': enc_params})
        resp = await self.http.get(full_url)

        def parse_msgs(result: Any) -> Any:
            data = result if isinstance(result, dict) else json.loads(result)
            group_msgs = data.get('groupMsgs', [])
            for i, gm in enumerate(group_msgs):
                group_msgs[i] = GroupMessage(self.ctx.uid or '', gm)
            return data
        return await self.http.resolve_response(resp, callback=parse_msgs)

    async def delete_chat(self, last_message: Dict[str, Any], thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User) -> Dict[str, Any]:
        thread_id_str = str(thread_id)
        is_group = thread_type == ThreadType.Group
        now_ms = str(int(time.time() * 1000))
        params = {'cliMsgId': now_ms, 'conver': last_message, 'onlyMe': 1, 'imei': self.ctx.imei}
        base_chat = self.get_service_url('chat', 'https://chat3-wpa.chat.zalo.me')
        base_group = self.get_service_url('group', 'https://group3-wpa.chat.zalo.me')
        if is_group:
            params['grid'] = thread_id_str
            endpoint = f'{base_group}/api/group/deleteconver'
        else:
            params['toid'] = thread_id_str
            endpoint = f'{base_chat}/api/message/deleteconver'
        return await self.post_encrypted(endpoint, params, query_params={'nretry': 0})
qtz_messages = MessagesAPI
