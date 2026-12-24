# 用 Blender 自带的 OpenImageDenoise 给线性画面降噪（ctypes 直接调，不装别的包）
import ctypes as C, glob, os, sys, numpy as np
_d=None
def _库():
    c=[p for s in sys.path for p in glob.glob(s+'/bpy/lib/libOpenImageDenoise.so*')+glob.glob(s+'/bpy/**/libOpenImageDenoise.so*',recursive=True)]
    return C.CDLL(sorted(set(c),key=len)[0])
def 降噪(im,线程=4):
    global _d,L
    if _d is None:
        L=_库(); L.oidnNewDevice.restype=C.c_void_p; L.oidnNewDevice.argtypes=[C.c_int]; L.oidnNewFilter.restype=C.c_void_p; L.oidnNewFilter.argtypes=[C.c_void_p,C.c_char_p]
        L.oidnSetDeviceInt.argtypes=[C.c_void_p,C.c_char_p,C.c_int]; L.oidnCommitDevice.argtypes=[C.c_void_p]; L.oidnSetFilterBool.argtypes=[C.c_void_p,C.c_char_p,C.c_bool]; L.oidnCommitFilter.argtypes=[C.c_void_p]; L.oidnExecuteFilter.argtypes=[C.c_void_p]; L.oidnReleaseFilter.argtypes=[C.c_void_p]
        L.oidnSetSharedFilterImage.argtypes=[C.c_void_p,C.c_char_p,C.c_void_p,C.c_int]+[C.c_size_t]*5; L.oidnGetDeviceError.argtypes=[C.c_void_p,C.POINTER(C.c_char_p)]; L.oidnGetDeviceError.restype=C.c_int
        _d=L.oidnNewDevice(1); L.oidnSetDeviceInt(_d,b'numThreads',线程); L.oidnCommitDevice(_d)
    a=np.ascontiguousarray(np.nan_to_num(im,nan=0,posinf=6e4),np.float32); o=np.empty_like(a); h,w,_=a.shape; f=L.oidnNewFilter(_d,b'RT')
    for n,x in((b'color',a),(b'output',o)): L.oidnSetSharedFilterImage(f,n,x.ctypes.data,3,w,h,0,0,0)
    L.oidnSetFilterBool(f,b'hdr',True); L.oidnCommitFilter(f); L.oidnExecuteFilter(f); e=C.c_char_p(); r=L.oidnGetDeviceError(_d,C.byref(e)); L.oidnReleaseFilter(f)
    if r: raise RuntimeError(e.value)
    return o
def 轻重(段名,对焦): return 1. if 段名!='铺满' else float(1-np.clip((对焦-.55)/.35,0,1))
