from enum import Enum, IntEnum

class ThreadType(IntEnum):
    User = 0
    Group = 1

class DestType(IntEnum):
    User = 1
    Group = 2
    Secret = 3
    OfficialAccount = 4
    Page = 5

class Gender(IntEnum):
    Male = 0
    Female = 1
    Unknown = -1

class AvatarSize(IntEnum):
    Small = 120
    Medium = 180
    Large = 240
    ExtraLarge = 360

class TextStyle(str, Enum):
    Bold = 'b'
    Italic = 'i'
    Underline = 'u'
    StrikeThrough = 's'
    Red = 'c_db342e'
    Orange = 'c_f27806'
    Yellow = 'c_f7b503'
    Green = 'c_15a85f'
    Small = 'f_13'
    Big = 'f_18'
    UnorderedList = 'lst_1'
    OrderedList = 'lst_2'
    Indent = 'indent'

class Urgency(IntEnum):
    Default = 0
    Important = 1
    Urgent = 2

class GroupType(IntEnum):
    Default = 0
    Community = 1

class BoardType(IntEnum):
    All = 0
    Note = 1
    Poll = 2

class GroupTopicType(IntEnum):
    Note = 0
    Poll = 1

class FriendEventType(IntEnum):
    Add = 0
    Cancel = 1
    Accept = 2
    Reject = 3

class GroupEventType(str, Enum):
    Join = 'join'
    Leave = 'leave'
    RemoveMember = 'remove_member'
    BlockMember = 'block_member'
    UpdateSetting = 'update_setting'
    NewLink = 'new_link'
    Update = 'update'
    CancelLink = 'cancel_link'
    ChangeName = 'change_name'
    ChangeAvatar = 'change_avatar'
    ReorderPinMsg = 'reorder_pin_msg'
    PinMsg = 'pin_msg'
    UnpinMsg = 'unpin_msg'
    AddAdmin = 'add_admin'
    RemoveAdmin = 'remove_admin'

class Reactions(str, Enum):
    HEART = '/-heart'
    LIKE = '/-strong'
    HAHA = ':>'
    WOW = ':o'
    CRY = ':-(('
    ANGRY = ':-h'
    KISS = ':-*'
    TEARS_OF_JOY = ":')"
    SHIT = '/-shit'
    ROSE = '/-rose'
    BROKEN_HEART = '/-break'
    DISLIKE = '/-weak'
    LOVE = ';xx'
    CONFUSED = ';-/'
    WINK = ';-)'
    FADE = '/-fade'
    SUN = '/-li'
    BIRTHDAY = '/-bd'
    BOMB = '/-bome'
    OK = '/-ok'
    PEACE = '/-v'
    THANKS = '/-thanks'
    PUNCH = '/-punch'
    SHARE = '/-share'
    PRAY = '_()_'
    NO = '/-no'
    BAD = '/-bad'
    LOVE_YOU = '/-loveu'
    SAD = '--b'
    VERY_SAD = ':(('
    COOL = 'x-)'
    NERD = '8-)'
    BIG_SMILE = ';-d'
    SUNGLASSES = 'b-)'
    NEUTRAL = ':--|'
    SAD_FACE = 'p-('
    BYE = ':-bye'
    SLEEPY = '|-)'
    WIPE = ':wipe'
    DIG = ':-dig'
    ANGUISH = '&-('
    HANDCLAP = ':handclap'
    ANGRY_FACE = '>-|'
    F_CHAIR = ':-f'
    L_CHAIR = ':-l'
    R_CHAIR = ':-r'
    SILENT = ';-x'
    SURPRISE = ':-o'
    EMBARRASSED = ';-s'
    AFRAID = ';-a'
    SAD2 = ':-<'
    BIG_LAUGH = ':))'
    RICH = '$-)'
    BEER = '/-beer'
    NONE = ''

class LoginQRCallbackEventType(IntEnum):
    QRCodeGenerated = 0
    QRCodeScanned = 1
    QRCodeExpired = 2
    QRCodeDeclined = 3
    GotLoginCredentials = 4

class CloseReason(IntEnum):
    Unknown = 0
    Normal = 1000
    GoingAway = 1001
    ProtocolError = 1002
    UnsupportedData = 1003
    NoStatusReceived = 1005
    AbnormalClosure = 1006
    InvalidFramePayloadData = 1007
    PolicyViolation = 1008
    MessageTooBig = 1009
    MissingExtension = 1010
    InternalError = 1011
    ServiceRestart = 1012
    TryAgainLater = 1013
    BadGateway = 1014
    TLSHandshake = 1015
    DuplicateConnection = 3000
    ManualClosure = 1000

class ReminderRepeatMode(IntEnum):
    Never = 0
    None_ = 0
    Daily = 1
    Weekly = 2
    Monthly = 3
    Yearly = 4
ReactionType = Reactions

class MsgType(str, Enum):
    Text = 'chat.text'
    Photo = 'chat.photo'
    Voice = 'chat.voice'
    Sticker = 'chat.sticker'
    Doodle = 'chat.doodle'
    Link = 'chat.link'
    Video = 'chat.video.msg'
    File = 'share.file'
    Gif = 'chat.gif'
    Location = 'chat.location.new'

class UploadAttachmentType(IntEnum):
    Photo = 1
    Video = 2
    Voice = 3
    File = 4
MessageType = MsgType
