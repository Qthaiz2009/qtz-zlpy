import unittest
import qtz
from qtz.models.attachment import Attachment, InMemoryAttachment
from qtz.models.enums import MessageType, MsgType, ReactionType, ThreadType
from qtz.models.group import Group, GroupMember
from qtz.models.message import Mention, Message, QuoteData
from qtz.models.poll import Poll, PollOption
from qtz.models.sticker import Sticker
from qtz.models.user import User

class TestModels(unittest.TestCase):

    def test_enums(self):
        self.assertEqual(ThreadType.User.value, 0)
        self.assertEqual(ThreadType.Group.value, 1)
        self.assertEqual(ReactionType.LIKE.value, '/-strong')
        self.assertEqual(ReactionType.HEART.value, '/-heart')
        self.assertEqual(ReactionType.HAHA.value, ':>')
        self.assertEqual(MessageType.Text.value, 'chat.text')
        self.assertIs(MessageType, MsgType)

    def test_attachment_model(self):
        data = b'Hello Attachment Test'
        att = Attachment.from_bytes(data, filename='file.bin')
        self.assertIsInstance(att, InMemoryAttachment)
        self.assertEqual(att.filename, 'file.bin')
        self.assertEqual(att.data, data)
        self.assertEqual(att.metadata.total_size, len(data))

    def test_message_model(self):
        msg = Message(msg_id='123456', cli_msg_id='cli_123', msg_type='chat.text', author_id='user_1', thread_id='grp_1', content='test message', thread_type=ThreadType.Group, timestamp=1600000000)
        self.assertEqual(msg.msg_id, '123456')
        self.assertEqual(msg.thread_id, 'grp_1')
        self.assertEqual(msg.sender_id, 'user_1')
        self.assertTrue(msg.is_group)

    def test_user_and_group_model(self):
        user = User(user_id='user_123', display_name='User Test', avatar='https://avatar.zalo.me/1')
        self.assertEqual(user.user_id, 'user_123')
        self.assertEqual(user.display_name, 'User Test')
        self.assertEqual(user.avatar_url, 'https://avatar.zalo.me/1')
        group = Group(group_id='group_123', name='QTZ Group', creator_id='user_123', total_member=5)
        self.assertEqual(group.group_id, 'group_123')
        self.assertEqual(group.name, 'QTZ Group')
        self.assertEqual(group.total_members, 5)

    def test_poll_and_sticker_model(self):
        poll = Poll(poll_id=1, question='Choice?', creator='user_123', options=[PollOption(option_id=1, content='A'), PollOption(option_id=2, content='B')])
        self.assertEqual(poll.question, 'Choice?')
        self.assertEqual(poll.creator_id, 'user_123')
        self.assertEqual(len(poll.options), 2)
        sticker = Sticker(id=1, cate_id=10)
        self.assertEqual(sticker.id, 1)
        self.assertEqual(sticker.category_id, 10)
if __name__ == '__main__':
    unittest.main()
