import asyncio
import inspect
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Union
from .client import Zalo, ZaloAPI
from .context import ZaloOptions
from .models.enums import AvatarSize, ReactionType, ThreadType
from .models.message import Mention, MultiMsgStyle, QuoteData
from .models.sticker import Sticker

class SyncRunner:
    _instance: Optional['SyncRunner'] = None

    def __init__(self) -> None:
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    @classmethod
    def get_instance(cls) -> 'SyncRunner':
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _run(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def run(self, coro: Any) -> Any:
        future = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return future.result()

    def stop(self) -> None:
        self._loop.call_soon_threadsafe(self._loop.stop)

class SyncSubAPI:

    def __init__(self, async_api: Any, runner: SyncRunner) -> None:
        self._async_api = async_api
        self._runner = runner

    def __getattr__(self, name: str) -> Any:
        attr = getattr(self._async_api, name)
        if inspect.iscoroutinefunction(attr):

            def wrapper(*args: Any, **kwargs: Any) -> Any:
                return self._runner.run(attr(*args, **kwargs))
            return wrapper
        return attr

class SyncZaloAPI:

    def __init__(self, async_api: ZaloAPI, runner: SyncRunner) -> None:
        self._async_api = async_api
        self._runner = runner
        self.ctx = async_api.ctx
        self.messages = SyncSubAPI(async_api.messages, runner)
        self.groups = SyncSubAPI(async_api.groups, runner)
        self.users = SyncSubAPI(async_api.users, runner)
        self.reactions = SyncSubAPI(async_api.reactions, runner)
        self.attachments = SyncSubAPI(async_api.attachments, runner)
        self.polls = SyncSubAPI(async_api.polls, runner)
        self.stickers = SyncSubAPI(async_api.stickers, runner)
        self.boards = SyncSubAPI(async_api.boards, runner)
        self.account = SyncSubAPI(async_api.account, runner)

    def on(self, event_name: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:

        def decorator(handler: Callable[..., Any]) -> Callable[..., Any]:
            if inspect.iscoroutinefunction(handler):
                self._async_api.listener.on(event_name, handler)
            else:

                async def async_handler(*args: Any, **kwargs: Any) -> Any:
                    return handler(*args, **kwargs)
                self._async_api.listener.on(event_name, async_handler)
            return handler
        return decorator

    def start_listener(self) -> None:
        self._runner.run(self._async_api.start_listener())

    def stop_listener(self) -> None:
        self._runner.run(self._async_api.stop_listener())

    def listen(self) -> None:
        self._runner.run(self._async_api.start_listener())
        try:
            while True:
                time.sleep(1)
        except (KeyboardInterrupt, SystemExit):
            self.stop_listener()

    def send_message(self, *args: Any, **kwargs: Any) -> Any:
        return self._runner.run(self._async_api.send_message(*args, **kwargs))

    def upload_attachment(self, *args: Any, **kwargs: Any) -> Any:
        return self._runner.run(self._async_api.upload_attachment(*args, **kwargs))

    def send_sticker(self, sticker: Union[Sticker, Dict[str, Any]], thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User) -> Any:
        return self._runner.run(self._async_api.send_sticker(sticker, thread_id, thread_type))

    def add_reaction(self, reaction: Union[ReactionType, str], message: Any) -> Any:
        return self._runner.run(self._async_api.add_reaction(reaction, message))

    def undo_message(self, msg_id: Union[str, int], cli_msg_id: Union[str, int], thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User) -> Any:
        return self._runner.run(self._async_api.undo_message(msg_id, cli_msg_id, thread_id, thread_type))

    def delete_message(self, msg_id: Union[str, int], cli_msg_id: Union[str, int], thread_id: Union[str, int], thread_type: ThreadType=ThreadType.User, only_me: bool=True) -> Any:
        return self._runner.run(self._async_api.delete_message(msg_id, cli_msg_id, thread_id, thread_type, only_me))

    def get_user_info(self, user_ids: Union[str, int, List[Union[str, int]]], avatar_size: AvatarSize=AvatarSize.Small) -> Any:
        return self._runner.run(self._async_api.get_user_info(user_ids, avatar_size))

    def find_user(self, phone_number: str, avatar_size: AvatarSize=AvatarSize.Large) -> Any:
        return self._runner.run(self._async_api.find_user(phone_number, avatar_size))

    def get_group_info(self, group_id: Union[str, int]) -> Any:
        return self._runner.run(self._async_api.get_group_info(group_id))

    def create_group(self, name: str, member_ids: List[Union[str, int]], avatar_source: Optional[Union[str, bytes]]=None) -> Any:
        return self._runner.run(self._async_api.create_group(name, member_ids, avatar_source))

    def fetch_account_info(self) -> Any:
        return self._runner.run(self._async_api.fetch_account_info())

    def close(self) -> None:
        self._runner.run(self._async_api.close())
        self._runner.stop()

    def __enter__(self) -> 'SyncZaloAPI':
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()
SyncZaloAPI.sendMessage = SyncZaloAPI.send_message
SyncZaloAPI.uploadAttachment = SyncZaloAPI.upload_attachment
SyncZaloAPI.sendSticker = SyncZaloAPI.send_sticker
SyncZaloAPI.addReaction = SyncZaloAPI.add_reaction
SyncZaloAPI.undoMessage = SyncZaloAPI.undo_message
SyncZaloAPI.deleteMessage = SyncZaloAPI.delete_message
SyncZaloAPI.getUserInfo = SyncZaloAPI.get_user_info
SyncZaloAPI.findUser = SyncZaloAPI.find_user
SyncZaloAPI.getGroupInfo = SyncZaloAPI.get_group_info
SyncZaloAPI.createGroup = SyncZaloAPI.create_group
SyncZaloAPI.fetchAccountInfo = SyncZaloAPI.fetch_account_info
qtz_sync_api = SyncZaloAPI

class SyncZalo:

    def __init__(self, options: Optional[ZaloOptions]=None) -> None:
        self.options = options or ZaloOptions()
        self._async_zalo = Zalo(options=self.options)
        self._runner = SyncRunner.get_instance()

    def login(self, imei: str, cookie: Union[str, Dict[str, Any], List[Dict[str, Any]]], user_agent: str, language: str='vi') -> SyncZaloAPI:
        async_api = self._runner.run(self._async_zalo.login(imei, cookie, user_agent, language))
        return SyncZaloAPI(async_api, self._runner)

    def login_qr(self, qr_path: str='qr.png', user_agent: Optional[str]=None, language: str='vi', callback: Optional[Callable[[Dict[str, Any]], Any]]=None) -> SyncZaloAPI:
        async_api = self._runner.run(self._async_zalo.login_qr(qr_path, user_agent, language, callback))
        return SyncZaloAPI(async_api, self._runner)
qtz_sync_zalo = SyncZalo
