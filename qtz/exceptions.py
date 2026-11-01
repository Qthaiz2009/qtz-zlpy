from typing import Any, Optional

class ZaloError(Exception):

    def __init__(self, message: str, code: Optional[int]=None, data: Any=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.data = data

    def __str__(self) -> str:
        if self.code is not None:
            return f'[{self.code}] {self.message}'
        return self.message
QTZException = ZaloError
qtz_exception = ZaloError

class ZaloApiError(ZaloError):
    pass

class ZaloAuthError(ZaloApiError):
    pass

class ZaloApiLoginQRAborted(ZaloAuthError):

    def __init__(self, message: str='Tiến trình quét QR đã bị hủy'):
        super().__init__(message)

class ZaloApiLoginQRDeclined(ZaloAuthError):

    def __init__(self, message: str='Đăng nhập QR bị từ chối từ thiết bị'):
        super().__init__(message)

class ZaloApiMissingImageMetadataGetter(ZaloApiError):

    def __init__(self, message: str='Thiếu image_metadata_getter'):
        super().__init__(message)

class ZaloCryptoError(ZaloError):
    pass

class ZaloNetworkError(ZaloError):
    pass
