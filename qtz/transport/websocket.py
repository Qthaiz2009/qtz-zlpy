import asyncio
import json
import logging
import struct
import time
from typing import Any, Callable, Coroutine, Dict, List, Optional, Union
import websockets
from websockets.exceptions import ConnectionClosed
from ..crypto.inflate import decode_event_data
from ..exceptions import ZaloApiError
from ..models import CloseReason, DeliveredEvent, FriendEvent, FriendEventType, GroupEvent, GroupEventType, GroupMessage, ReactionEvent, Reactions, SeenEvent, ThreadType, TypingEvent, UndoEvent, UserMessage
logger = logging.getLogger('qtz.transport.websocket')
HEADER_STRUCT = struct.Struct('<BHB')

class ZaloWebSocketListener:

    def __init__(self, ctx: Any, urls: list[str]):
        self.ctx = ctx
        self.urls = urls if urls else []
        self.current_url_index = 0
        self.cipher_key: Optional[str] = None
        self.ws: Optional[Any] = None
        self.is_running = False
        self.request_id = 0
        self._ping_task: Optional[asyncio.Task] = None
        self._listen_task: Optional[asyncio.Task] = None
        self._handlers: Dict[str, List[Callable]] = {'connected': [], 'disconnected': [], 'message': [], 'user_message': [], 'group_message': [], 'reaction': [], 'undo': [], 'typing': [], 'seen': [], 'delivered': [], 'group_event': [], 'friend_event': [], 'upload_attachment': [], 'raw_event': [], 'error': []}

    def on(self, event_name: str, handler: Optional[Callable]=None) -> Union[Callable, Any]:

        def decorator(fn: Callable) -> Callable:
            if event_name in self._handlers:
                self._handlers[event_name].append(fn)
            else:
                self._handlers[event_name] = [fn]
            return fn
        if handler is not None:
            return decorator(handler)
        return decorator

    async def _emit(self, event_name: str, *args: Any, **kwargs: Any) -> None:
        handlers = self._handlers.get(event_name, [])
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    asyncio.create_task(handler(*args, **kwargs))
                else:
                    handler(*args, **kwargs)
            except Exception as exc:
                logger.error('Lỗi khi thực thi handler cho %s: %s', event_name, exc, exc_info=True)

    def _get_current_ws_url(self) -> str:
        base_url = self.urls[self.current_url_index]
        return self.ctx.make_url(base_url, {'t': int(time.time() * 1000)}, with_api_version=True)

    async def start(self, retry_on_close: bool=True) -> None:
        self.is_running = True
        while self.is_running:
            ws_url = self._get_current_ws_url()
            cookie_str = self.ctx.get_cookie_string()
            headers = {'origin': 'https://chat.zalo.me', 'user-agent': self.ctx.user_agent or 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', 'cookie': cookie_str}
            try:
                logger.info('Đang kết nối tới WebSocket Zalo: %s', ws_url)
                async with websockets.connect(ws_url, additional_headers=headers, ping_interval=None, max_size=10 * 1024 * 1024) as ws:
                    self.ws = ws
                    logger.info('Kết nối WebSocket Zalo thành công!')
                    await self._emit('connected')
                    ping_interval = 30.0
                    try:
                        ping_interval = float(self.ctx.settings.get('features', {}).get('socket', {}).get('ping_interval', 30000)) / 1000.0
                    except Exception:
                        pass
                    self._ping_task = asyncio.create_task(self._ping_loop(ping_interval))
                    async for raw_msg in ws:
                        if isinstance(raw_msg, bytes):
                            await self._handle_raw_message(raw_msg)
            except ConnectionClosed as exc:
                logger.warning('WebSocket đóng kết nối: code=%s, reason=%s', exc.code, exc.reason)
                await self._emit('disconnected', exc.code, exc.reason)
                if not retry_on_close or not self.is_running:
                    break
                await self._handle_reconnect(exc.code)
            except Exception as exc:
                logger.error('Lỗi WebSocket Listener: %s', exc, exc_info=True)
                await self._emit('error', exc)
                if not retry_on_close or not self.is_running:
                    break
                await asyncio.sleep(3.0)
            finally:
                if self._ping_task and (not self._ping_task.done()):
                    self._ping_task.cancel()

    async def _handle_reconnect(self, code: Optional[int]) -> None:
        if len(self.urls) > 1:
            self.current_url_index = (self.current_url_index + 1) % len(self.urls)
            logger.info('Đổi endpoint WebSocket sang %s', self.urls[self.current_url_index])
        await asyncio.sleep(2.0)

    async def _ping_loop(self, interval: float) -> None:
        while self.is_running:
            await asyncio.sleep(interval)
            try:
                ping_payload = {'version': 1, 'cmd': 2, 'subCmd': 1, 'data': {'eventId': int(time.time() * 1000)}}
                await self.send_ws(ping_payload, require_id=False)
            except Exception as exc:
                logger.debug('Lỗi gửi ping WS: %s', exc)

    async def send_ws(self, payload: dict[str, Any], require_id: bool=True) -> None:
        if not self.ws:
            return
        if require_id:
            if 'data' not in payload:
                payload['data'] = {}
            payload['data']['req_id'] = f'req_{self.request_id}'
            self.request_id += 1
        json_bytes = json.dumps(payload.get('data', {})).encode('utf-8')
        header = HEADER_STRUCT.pack(payload.get('version', 1), payload.get('cmd', 0), payload.get('subCmd', 0))
        await self.ws.send(header + json_bytes)

    async def _handle_raw_message(self, frame: bytes) -> None:
        if len(frame) < 4:
            return
        version, cmd, sub_cmd = HEADER_STRUCT.unpack(frame[:4])
        payload_bytes = frame[4:]
        if not payload_bytes:
            return
        try:
            payload_str = payload_bytes.decode('utf-8')
            parsed = json.loads(payload_str)
        except Exception:
            return
        if version == 1 and cmd == 1 and (sub_cmd == 1) and ('key' in parsed):
            self.cipher_key = parsed['key']
            logger.info('Đã nhận cipherKey giải mã sự kiện WebSocket.')
            return
        if version == 1 and cmd == 3000:
            logger.warning('Tài khoản Zalo được mở ở nơi khác! Đóng kết nối.')
            if self.ws:
                await self.ws.close(code=CloseReason.DuplicateConnection)
            return
        if version == 1 and cmd == 501 and (sub_cmd == 0):
            event_decoded = decode_event_data(parsed, self.cipher_key)
            inner_data = event_decoded.get('data', {})
            msgs = inner_data.get('msgs', [])
            for msg_item in msgs:
                content = msg_item.get('content')
                if isinstance(content, dict) and 'deleteMsg' in content:
                    undo_ev = UndoEvent.from_dict(self.ctx.uid or '', msg_item, is_group=False)
                    if undo_ev.is_self and (not self.ctx.options.self_listen):
                        continue
                    await self._emit('undo', undo_ev)
                else:
                    u_msg = UserMessage(self.ctx.uid or '', msg_item)
                    if u_msg.is_self and (not self.ctx.options.self_listen):
                        continue
                    await self._emit('user_message', u_msg)
                    await self._emit('message', u_msg)
        elif version == 1 and cmd == 521 and (sub_cmd == 0):
            event_decoded = decode_event_data(parsed, self.cipher_key)
            inner_data = event_decoded.get('data', {})
            group_msgs = inner_data.get('groupMsgs', [])
            for msg_item in group_msgs:
                content = msg_item.get('content')
                if isinstance(content, dict) and 'deleteMsg' in content:
                    undo_ev = UndoEvent.from_dict(self.ctx.uid or '', msg_item, is_group=True)
                    if undo_ev.is_self and (not self.ctx.options.self_listen):
                        continue
                    await self._emit('undo', undo_ev)
                else:
                    g_msg = GroupMessage(self.ctx.uid or '', msg_item)
                    if g_msg.is_self and (not self.ctx.options.self_listen):
                        continue
                    await self._emit('group_message', g_msg)
                    await self._emit('message', g_msg)
        elif version == 1 and cmd == 601 and (sub_cmd == 0):
            event_decoded = decode_event_data(parsed, self.cipher_key)
            inner_data = event_decoded.get('data', {})
            controls = inner_data.get('controls', [])
            for ctrl in controls:
                content = ctrl.get('content', {})
                act_type = content.get('act_type')
                if act_type == 'file_done':
                    file_id = str(content.get('fileId', ''))
                    data_obj = {'file_url': content.get('data', {}).get('url'), 'file_id': file_id}
                    cb = self.ctx.upload_callbacks.pop(file_id)
                    if cb:
                        if isinstance(cb, asyncio.Future):
                            if not cb.done():
                                cb.set_result(data_obj)
                        elif callable(cb):
                            if asyncio.iscoroutinefunction(cb):
                                asyncio.create_task(cb(data_obj))
                            else:
                                cb(data_obj)
                    await self._emit('upload_attachment', data_obj)
                elif act_type == 'group':
                    act = content.get('act', '')
                    if act == 'join_reject':
                        continue
                    raw_grp = content.get('data')
                    grp_data = json.loads(raw_grp) if isinstance(raw_grp, str) else raw_grp
                    try:
                        grp_type = GroupEventType(act)
                    except ValueError:
                        grp_type = GroupEventType.UNKNOWN
                    grp_ev = GroupEvent(type=grp_type, thread_id=str((grp_data or {}).get('groupId', '')), actor_id=str(content.get('actorId', '')), action=act, is_self=str(content.get('actorId', '')) == str(self.ctx.uid), data=grp_data, raw_data=ctrl)
                    if grp_ev.is_self and (not self.ctx.options.self_listen):
                        continue
                    await self._emit('group_event', grp_ev)
                elif act_type == 'fr':
                    act = content.get('act', '')
                    if act == 'req':
                        continue
                    raw_fr = content.get('data')
                    fr_data = json.loads(raw_fr) if isinstance(raw_fr, str) else raw_fr
                    fr_ev = FriendEvent(type=FriendEventType.UNKNOWN, thread_id=str((fr_data or {}).get('uid', '')), is_self=False, data=fr_data, raw_data=ctrl)
                    await self._emit('friend_event', fr_ev)
        elif cmd == 612:
            event_decoded = decode_event_data(parsed, self.cipher_key)
            inner_data = event_decoded.get('data', {})
            reacts = inner_data.get('reacts', [])
            for r in reacts:
                if isinstance(r.get('content'), str):
                    try:
                        r['content'] = json.loads(r['content'])
                    except Exception:
                        pass
                react_ev = ReactionEvent.from_dict(self.ctx.uid or '', r, is_group=False)
                if react_ev.is_self and (not self.ctx.options.self_listen):
                    continue
                await self._emit('reaction', react_ev)
            react_groups = inner_data.get('reactGroups', [])
            for rg in react_groups:
                if isinstance(rg.get('content'), str):
                    try:
                        rg['content'] = json.loads(rg['content'])
                    except Exception:
                        pass
                react_ev = ReactionEvent.from_dict(self.ctx.uid or '', rg, is_group=True)
                if react_ev.is_self and (not self.ctx.options.self_listen):
                    continue
                await self._emit('reaction', react_ev)
        elif cmd == 602 and sub_cmd == 0:
            event_decoded = decode_event_data(parsed, self.cipher_key)
            actions = event_decoded.get('data', {}).get('actions', [])
            for act in actions:
                if act.get('act_type') == 'typing':
                    raw_typing_data = act.get('data', '')
                    try:
                        t_data = json.loads(f'{{{raw_typing_data}}}')
                    except Exception:
                        t_data = {}
                    if act.get('act') == 'typing':
                        typing_ev = TypingEvent.from_user(t_data)
                    else:
                        typing_ev = TypingEvent.from_group(t_data)
                    await self._emit('typing', typing_ev)
        elif cmd in (502, 522) and sub_cmd == 0:
            event_decoded = decode_event_data(parsed, self.cipher_key)
            inner_data = event_decoded.get('data', {})
            delivereds = inner_data.get('delivereds', [])
            for d in delivereds:
                deliv_ev = DeliveredEvent.from_dict(d, is_group=cmd == 522)
                await self._emit('delivered', deliv_ev)
            seens = inner_data.get('seens') or inner_data.get('groupSeens') or []
            for s in seens:
                seen_ev = SeenEvent.from_group(s) if cmd == 522 else SeenEvent.from_user(s)
                await self._emit('seen', seen_ev)
        await self._emit('raw_event', parsed)

    async def stop(self) -> None:
        self.is_running = False
        if self._ping_task and (not self._ping_task.done()):
            self._ping_task.cancel()
        if self.ws:
            try:
                await self.ws.close(code=CloseReason.ManualClosure)
            except Exception:
                pass
            self.ws = None
QTZWebSocketListener = ZaloWebSocketListener
ZaloListener = ZaloWebSocketListener
qtz_websocket_listener = ZaloWebSocketListener
