import hashlib
from typing import Any, Mapping

def get_sign_key(req_type: str, params: Mapping[str, Any]) -> str:
    sorted_keys = sorted(params.keys())
    data_str = f'zsecure{req_type}' + ''.join((str(params[k]) for k in sorted_keys if params.get(k) is not None))
    return hashlib.md5(data_str.encode('utf-8')).hexdigest()

class Signer:

    @staticmethod
    def get_sign_key(req_type: str, params: Mapping[str, Any]) -> str:
        return get_sign_key(req_type, params)
    sign = get_sign_key
    sign_key = get_sign_key
