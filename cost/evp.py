"""Small verification-only binding to Linux OpenSSL 3.5's one-shot EVP API."""

from contextlib import contextmanager
from ctypes import CDLL, c_char_p, c_int, c_size_t, c_void_p


class ProviderError(Exception):
    pass


class OpenSSL:
    def __init__(self):
        lib = CDLL("libcrypto.so.3")

        def bind(name, result, *args):
            function = getattr(lib, name)
            function.restype = result
            function.argtypes = args
            return function

        ptr = c_void_p
        self.version = bind("OpenSSL_version", c_char_p, c_int)(0).decode("ascii")
        self.flags = bind("OpenSSL_version", c_char_p, c_int)(1).decode("ascii")
        self.load = bind("EVP_PKEY_new_raw_public_key_ex", ptr, ptr, c_char_p, c_char_p,
                         c_char_p, c_size_t)
        self.free = bind("EVP_PKEY_free", None, ptr)
        self.new_ctx = bind("EVP_MD_CTX_new", ptr)
        self.free_ctx = bind("EVP_MD_CTX_free", None, ptr)
        self.init = bind("EVP_DigestVerifyInit_ex", c_int, ptr, ptr, ptr, ptr, c_char_p, ptr, ptr)
        self.check = bind("EVP_DigestVerify", c_int, ptr, c_char_p, c_size_t, c_char_p, c_size_t)
        self.clear = bind("ERR_clear_error", None)

    @contextmanager
    def key(self, algorithm, raw):
        key = self.load(None, algorithm.encode("ascii"), b"provider=default", raw, len(raw))
        if not key:
            raise ProviderError("public key import unavailable")
        try:
            yield key
        finally:
            self.free(key)

    def verify(self, key, signature, message):
        ctx = self.new_ctx()
        if not ctx:
            raise ProviderError("context allocation failed")
        try:
            if self.init(ctx, None, None, None, b"provider=default", key, None) != 1:
                raise ProviderError("verification unavailable")
            result = self.check(ctx, signature, len(signature), message, len(message))
            if result == 0:
                self.clear()
                return False
            if result != 1:
                raise ProviderError("verification error")
            return True
        finally:
            self.free_ctx(ctx)
