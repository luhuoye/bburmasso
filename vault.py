"""Windows user-bound DPAPI; not a security boundary against same-user processes."""
import ctypes, os
from ctypes import wintypes
class Blob(ctypes.Structure):
    _fields_=[('size',wintypes.DWORD),('data',ctypes.POINTER(ctypes.c_ubyte))]
def protect(data, decrypt=False):
    if os.name!='nt': raise RuntimeError('密钥保护仅支持 Windows')
    buf=ctypes.create_string_buffer(data); src=Blob(len(data),ctypes.cast(buf,ctypes.POINTER(ctypes.c_ubyte))); dst=Blob()
    crypt=ctypes.windll.crypt32
    fn=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
    fn.argtypes=[ctypes.POINTER(Blob),ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(Blob)]
    fn.restype=wintypes.BOOL
    if not fn(ctypes.byref(src),None,None,None,None,1,ctypes.byref(dst)): raise ctypes.WinError()
    try: return ctypes.string_at(dst.data,dst.size)
    finally: ctypes.windll.kernel32.LocalFree(ctypes.cast(dst.data,ctypes.c_void_p))
def getkey(root,create=False):
    from pathlib import Path
    from cryptography.fernet import Fernet
    p=Path(root)/'private'/'key.dpapi'
    if create:
        p.parent.mkdir(parents=True,exist_ok=True); key=Fernet.generate_key();p.write_bytes(protect(key));return key
    return protect(p.read_bytes(),True)
