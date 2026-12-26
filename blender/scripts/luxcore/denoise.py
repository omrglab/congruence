"""Intel Open Image Denoise (the copy that ships with Blender) on linear float images, guided by albedo + normal."""
import ctypes as C, os, numpy as np
_l = None
DLL = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.shared"
def denoise(img, aov=None):
    global _l
    if _l is None:
        os.add_dll_directory(DLL)
        _l = C.CDLL(DLL + r"\OpenImageDenoise.dll"); P = C.c_void_p; Z = C.c_size_t
        for n, r, a in (("oidnNewDevice", P, [C.c_int]), ("oidnCommitDevice", None, [P]), ("oidnNewFilter", P, [P, C.c_char_p]), ("oidnNewBuffer", P, [P, Z]), ("oidnReadBuffer", None, [P, Z, Z, P]), ("oidnWriteBuffer", None, [P, Z, Z, P]), ("oidnReleaseBuffer", None, [P]), ("oidnReleaseFilter", None, [P]), ("oidnReleaseDevice", None, [P]),
                        ("oidnSetFilterImage", None, [P, C.c_char_p, P, C.c_int, Z, Z, Z, Z, Z]), ("oidnSetFilterBool", None, [P, C.c_char_p, C.c_bool]), ("oidnCommitFilter", None, [P]), ("oidnExecuteFilter", None, [P]),
                        ("oidnGetDeviceError", C.c_int, [P, C.POINTER(C.c_char_p)])):
            f = getattr(_l, n); f.restype = r; f.argtypes = a
    h, w = img.shape[:2]; dev = _l.oidnNewDevice(0); _l.oidnCommitDevice(dev); flt = _l.oidnNewFilter(dev, b"RT"); nb = h * w * 12
    def buf(a=None):
        b = _l.oidnNewBuffer(dev, nb); bufs.append(b)
        if a is not None: a = np.ascontiguousarray(a, np.float32); _l.oidnWriteBuffer(b, 0, nb, a.ctypes.data)
        return b
    bufs = []; out = buf()
    for n, a in ((b"color", img),) + (((b"albedo", np.clip(aov[..., :3], 0, 1)), (b"normal", aov[..., 3:])) if aov is not None else ()): _l.oidnSetFilterImage(flt, n, buf(a), 3, w, h, 0, 0, 0)
    _l.oidnSetFilterImage(flt, b"output", out, 3, w, h, 0, 0, 0); _l.oidnSetFilterBool(flt, b"hdr", True); _l.oidnSetFilterBool(flt, b"cleanAux", aov is not None)
    _l.oidnCommitFilter(flt); _l.oidnExecuteFilter(flt); e = C.c_char_p()
    if _l.oidnGetDeviceError(dev, C.byref(e)): raise RuntimeError(e.value)
    o = np.empty((h, w, 3), np.float32); _l.oidnReadBuffer(out, 0, nb, o.ctypes.data)
    for b in bufs: _l.oidnReleaseBuffer(b)
    _l.oidnReleaseFilter(flt); _l.oidnReleaseDevice(dev); return o
