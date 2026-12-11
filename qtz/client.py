import asyncio
import json
import logging
from typing import Any, Callable, Dict, List, Optional, Union
import httpx
from .apis.account import AccountAPI
from .apis.attachments import AttachmentsAPI
from .apis.auth import get_server_info, login, login_qr
from .apis.base import DEFAULT_SERVICE_MAP
from .apis.boards import BoardsAPI
from .apis.groups import GroupsAPI
from .apis.messages import MessagesAPI
from .apis.polls import PollsAPI
from .apis.reactions import ReactionsAPI
from .apis.stickers import StickersAPI
from .apis.users import UsersAPI
from .context import ZaloContext, ZaloOptions
from .exceptions import ZaloApiError
from .models.enums import AvatarSize, ReactionType, ThreadType
from .models.message import Mention, MessageRecipient, MessageResponse, MultiMsgStyle, QuoteData
from .models.sticker import Sticker
from .transport.http import AsyncHttpTransport
from .transport.websocket import ZaloListener
from .utils import generate_zalo_uuid
logger = logging.getLogger('qtz.client')

def _normalize_cookies(cookies_raw: Union[str, Dict[str, Any], List[Dict[str, Any]]]) -> httpx.Cookies:
    jar = httpx.Cookies()
    parsed = cookies_raw
    if isinstance(cookies_raw, str):
        trimmed = cookies_raw.strip()
        if trimmed.startswith(('[', '{')):
            try:
                parsed = json.loads(trimmed)
            except Exception:
                parsed = cookies_raw
        else:
            for item in trimmed.split(';'):
                item = item.strip()
                if not item or '=' not in item:
                    continue
                k, v = item.split('=', 1)
                jar.set(k.strip(), v.strip(), domain='zalo.me')
                jar.set(k.strip(), v.strip(), domain='zaloapp.com')
            return jar
    if isinstance(parsed, dict):
        if 'cookies' in parsed and isinstance(parsed['cookies'], list):
            parsed = parsed['cookies']
        else:
            for k, v in parsed.items():
                if isinstance(v, str):
                    jar.set(k, v, domain='zalo.me')
                    jar.set(k, v, domain='zaloapp.com')
            return jar
    if isinstance(parsed, list):
        for item in parsed:
            if not isinstance(item, dict):
                continue
            name = item.get('name') or item.get('key')
            val = item.get('value')
            dom = item.get('domain') or 'zalo.me'
            if dom.startswith('.'):
                dom = dom[1:]
            path = item.get('path') or '/'
            if name and val is not None:
                jar.set(str(name), str(val), domain=dom, path=path)
                if 'zalo.me' in dom:
                    jar.set(str(name), str(val), domain='zaloapp.com', path=path)
                elif 'zaloapp.com' in dom:
                    jar.set(str(name), str(val), domain='zalo.me', path=path)
    return jar

def _resolve_message_ref(message: Any) -> Optional[tuple[Any, Any, Any, ThreadType]]:
    """Resolve (msg_id, cli_msg_id, thread_id, thread_type) from a Message-like object or dict."""
    if message is None:
        return None
    if isinstance(message, dict):
        msg_id = message.get('msgId', message.get('msg_id'))
        cli_msg_id = message.get('cliMsgId', message.get('cli_msg_id'))
        thread_id = message.get('threadId', message.get('thread_id', message.get('idTo')))
        thread_type = message.get('threadType', message.get('thread_type'))
        if thread_type is None and message.get('grid'):
            thread_type = ThreadType.Group
    else:
        msg_id = getattr(message, 'msg_id', None)
        cli_msg_id = getattr(message, 'cli_msg_id', None)
        thread_id = getattr(message, 'thread_id', None)
        thread_type = getattr(message, 'thread_type', None)
    if msg_id is None or cli_msg_id is None or thread_id is None:
        return None
    if isinstance(thread_type, str):
        normalized = thread_type.strip().lower()
        thread_type = ThreadType.Group if normalized in ('group', '1') else ThreadType.User
    elif thread_type is None:
        thread_type = ThreadType.User
    else:
        try:
            thread_type = ThreadType(int(thread_type))
        except (TypeError, ValueError):
            thread_type = ThreadType.User
    return (msg_id, cli_msg_id, thread_id, thread_type)


class ZaloAPI:

    def __init__(self, ctx: ZaloContext, service_map: Optional[Dict[str, Any]]=None, ws_endpoints: Optional[List[str]]=None) -> None:
        self.ctx = ctx
        self.service_map = dict(DEFAULT_SERVICE_MAP)
        if service_map:
            self.service_map.update(service_map)
        self.ws_endpoints = ws_endpoints or ['wss://chat-wpa.chat.zalo.me/ws/chat', 'wss://tt-chat-wpa.chat.zalo.me/ws/chat']
        self.http = AsyncHttpTransport(ctx)
        self.messages = MessagesAPI(self.ctx, self.http, self.service_map)
        self.groups = GroupsAPI(self.ctx, self.http, self.service_map)
        self.users = UsersAPI(self.ctx, self.http, self.service_map)
        self.reactions = ReactionsAPI(self.ctx, self.http, self.service_map)
        self.attachments = AttachmentsAPI(self.ctx, self.http, self.service_map)
        self.polls = PollsAPI(self.ctx, self.http, self.service_map)
        self.stickers = StickersAPI(self.ctx, self.http, self.service_map)
        self.boards = BoardsAPI(self.ctx, self.http, self.service_map)
        self.account = AccountAPI(self.ctx, self.http, self.service_map)
        self.listener = ZaloListener(self.ctx, self.ws_endpoints)

    def on(self, event_name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:

        def decorator(handler: Callable[..., Any]) -> Callable[..., Any]:
            self.listener.on(event_name, handler)
            return handler
        return decorator

    async def start_listener(self) -> None:
        await self.listener.start()

    async def stop_listener(self) -> None:
        await self.listener.stop()

    async def listen(self) -> None:
        await self.listener.listen()

    async def send_message(self, *args: Any, **kwargs: Any) -> Any:
        return await self.messages.send_message(*args, **kwargs)

    async def upload_attachment(self, *args: Any, **kwargs: Any) -> Any:
        return await self.attachments.upload_attachment(*args, **kwargs)

    async def send_sticker(self, sticker: Union[Sticker, Dict[str, Any]], thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User) -> Dict[str, Any]:
        return await self.stickers.send_sticker(sticker, thread_id, thread_type)

    async def add_reaction(self, reaction: Union[ReactionType, str], message: Any=None, cli_msg_id: Any=None, thread_id: Any=None, thread_type: ThreadType=ThreadType.User) -> Dict[str, Any]:
        ref = _resolve_message_ref(message)
        if ref is not None:
            msg_id, cli_msg_id, thread_id, thread_type = ref
        else:
            msg_id = message
        return await self.reactions.add_reaction(reaction, msg_id, cli_msg_id, thread_id, thread_type)

    async def undo_message(self, msg_id: Union[str, int], cli_msg_id: Union[str, int], thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User) -> Dict[str, Any]:
        return await self.messages.undo(msg_id, cli_msg_id, thread_id, thread_type)

    async def delete_message(self, msg_id: Union[str, int], cli_msg_id: Union[str, int], thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User, only_me: bool=True, owner_id: Optional[Union[str, int]]=None) -> Dict[str, Any]:
        return await self.messages.delete_message(msg_id, cli_msg_id, thread_id, thread_type, owner_id=owner_id, only_me=only_me)

    async def get_user_info(self, user_ids: Union[str, int, List[Union[str, int]]], avatar_size: AvatarSize=AvatarSize.Small) -> Dict[str, Any]:
        return await self.users.get_user_info(user_ids, avatar_size)

    async def find_user(self, phone_number: str, avatar_size: AvatarSize=AvatarSize.Large) -> Dict[str, Any]:
        return await self.users.find_user(phone_number, avatar_size)

    async def get_group_info(self, group_id: Union[str, int]) -> Dict[str, Any]:
        return await self.groups.get_group_info(group_id)

    async def create_group(self, name: str, member_ids: List[Union[str, int]], avatar_source: Optional[Union[str, bytes]]=None) -> Dict[str, Any]:
        return await self.groups.create_group(member_ids, name, avatar_source)

    async def fetch_account_info(self) -> Dict[str, Any]:
        return await self.account.fetch_account_info()

    async def close(self) -> None:
        await self.stop_listener()
        await self.http.close()

    async def __aenter__(self) -> 'ZaloAPI':
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.close()
ZaloAPI.sendMessage = ZaloAPI.send_message
ZaloAPI.uploadAttachment = ZaloAPI.upload_attachment
ZaloAPI.sendSticker = ZaloAPI.send_sticker
ZaloAPI.addReaction = ZaloAPI.add_reaction
ZaloAPI.undoMessage = ZaloAPI.undo_message
ZaloAPI.deleteMessage = ZaloAPI.delete_message
ZaloAPI.getUserInfo = ZaloAPI.get_user_info
ZaloAPI.findUser = ZaloAPI.find_user
ZaloAPI.getGroupInfo = ZaloAPI.get_group_info
ZaloAPI.createGroup = ZaloAPI.create_group
ZaloAPI.fetchAccountInfo = ZaloAPI.fetch_account_info
qtz_api = ZaloAPI

class Zalo:

    def __init__(self, options: Optional[ZaloOptions]=None) -> None:
        self.options = options or ZaloOptions()
        self.enable_encrypt_param = True

    async def login(self, imei: str, cookie: Union[str, Dict[str, Any], List[Dict[str, Any]]], user_agent: str, language: str='vi') -> ZaloAPI:
        if not imei or not cookie or (not user_agent):
            raise ZaloApiError('Thiếu tham số bắt buộc: imei, cookie hoặc userAgent')
        ctx = ZaloContext(options=self.options, imei=imei, user_agent=user_agent, language=language)
        if isinstance(cookie, str):
            ctx.set_cookies_from_string(cookie)
        elif isinstance(cookie, dict):
            if 'cookies' in cookie and isinstance(cookie['cookies'], list):
                for item in cookie['cookies']:
                    if isinstance(item, dict) and ('name' in item or 'key' in item) and 'value' in item:
                        ctx.set_cookie(item.get('name') or item.get('key'), str(item.get('value')))
            else:
                for k, v in cookie.items():
                    ctx.set_cookie(k, str(v))
        elif isinstance(cookie, list):
            for item in cookie:
                if isinstance(item, dict) and ('name' in item or 'key' in item) and 'value' in item:
                    ctx.set_cookie(item.get('name') or item.get('key'), str(item.get('value')))
        ctx.cookie = _normalize_cookies(cookie)
        http = AsyncHttpTransport(ctx)
        try:
            login_data = await login(ctx, http, self.enable_encrypt_param)
            if not login_data:
                raise ZaloApiError('Đăng nhập thất bại: Máy chủ không trả về thông tin đăng nhập')
            try:
                server_info = await get_server_info(ctx, http, False)
            except Exception:
                server_info = {}
            ctx.secret_key = login_data.get('zpw_enk', '')
            ctx.uid = str(login_data.get('uid', ''))
            ctx.settings = server_info.get('setttings') or server_info.get('settings') or login_data.get('settings') or {}
            ctx.extra_ver = server_info.get('extra_ver') or login_data.get('extra_ver') or {}
            ctx.login_info = login_data
            logger.info('Đăng nhập thành công với UID: %s', ctx.uid)
            zpw_service_map = login_data.get('zpw_service_map_v3') or server_info.get('zpw_service_map_v3')
            zpw_ws = login_data.get('zpw_ws') or server_info.get('zpw_ws')
            return ZaloAPI(ctx, zpw_service_map, zpw_ws)
        except Exception:
            await http.close()
            raise

    async def login_qr(self, qr_path: str='qr.png', user_agent: Optional[str]=None, language: str='vi', callback: Optional[Callable[[Dict[str, Any]], Any]]=None) -> ZaloAPI:
        ua = user_agent or 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0'
        ctx = ZaloContext(options=self.options, user_agent=ua, language=language)
        http = AsyncHttpTransport(ctx)
        try:
            qr_res = await login_qr(ctx=ctx, http=http, qr_path=qr_path, callback=callback)
            cookies_list = qr_res.get('cookies', [])
            imei = generate_zalo_uuid(ua)
            return await self.login(imei=imei, cookie=cookies_list, user_agent=ua, language=language)
        finally:
            await http.close()
qtz_zalo = Zalo

def Client(sync: bool=False, options: Optional[ZaloOptions]=None, imei: Optional[str]=None, cookie: Optional[Union[str, Dict[str, Any], List[Dict[str, Any]]]]=None, user_agent: Optional[str]=None, language: str='vi', secret_key: Optional[str]=None, uid: Optional[str]=None, **kwargs: Any) -> Any:
    if secret_key and uid:
        ctx = ZaloContext(options=options or ZaloOptions(), imei=imei, user_agent=user_agent or 'Mozilla/5.0', language=language, secret_key=secret_key, uid=str(uid))
        if cookie:
            if isinstance(cookie, str):
                ctx.set_cookies_from_string(cookie)
            ctx.cookie = _normalize_cookies(cookie)
            for jar_cookie in getattr(ctx.cookie, 'jar', []):
                ctx.set_cookie(jar_cookie.name, jar_cookie.value)
        if sync:
            from .sync import SyncRunner, SyncZaloAPI
            runner = SyncRunner.get_instance()
            async_api = ZaloAPI(ctx)
            return SyncZaloAPI(async_api, runner)
        return ZaloAPI(ctx)
    if sync:
        from .sync import SyncZalo
        return SyncZalo(options=options)
    return Zalo(options=options)
SyncClient = None

def _init_sync() -> None:
    global SyncClient
    from .sync import SyncZalo
    SyncClient = SyncZalo
_init_sync()
