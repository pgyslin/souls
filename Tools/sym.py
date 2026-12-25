"""Resolves addresses of the game module. Usage: sym.py hexoffset ..."""
import ctypes as C, sys, os
from ctypes import wintypes as W
d = C.WinDLL("dbghelp"); d.SymSetOptions(0x12); H = W.HANDLE(1234); B = os.path.abspath("Binaries/Win64"); f = f"{B}\\UnrealEditor-Suture.dll"
d.SymInitializeW(H, B, False); d.SymLoadModuleExW.restype = C.c_uint64; d.SymLoadModuleExW.argtypes = [W.HANDLE, W.HANDLE, C.c_wchar_p, C.c_wchar_p, C.c_uint64, W.DWORD, C.c_void_p, W.DWORD]; base = d.SymLoadModuleExW(H, None, f, None, 0x10000000, 0, None, 0)
class SI(C.Structure): _fields_ = [("SizeOfStruct", W.ULONG), ("TypeIndex", W.ULONG), ("Res", C.c_uint64 * 2), ("Index", W.ULONG), ("Size", W.ULONG), ("ModBase", C.c_uint64), ("Flags", W.ULONG), ("Value", C.c_uint64), ("Address", C.c_uint64), ("Register", W.ULONG), ("Scope", W.ULONG), ("Tag", W.ULONG), ("NameLen", W.ULONG), ("MaxNameLen", W.ULONG), ("Name", C.c_char * 1024)]
class LI(C.Structure): _fields_ = [("Size", W.DWORD), ("Key", C.c_void_p), ("Line", W.DWORD), ("File", C.c_wchar_p), ("Addr", C.c_uint64)]
d.SymFromAddr.argtypes = [W.HANDLE, C.c_uint64, C.POINTER(C.c_uint64), C.POINTER(SI)]; d.SymGetLineFromAddrW64.argtypes = [W.HANDLE, C.c_uint64, C.POINTER(W.DWORD), C.POINTER(LI)]
for a in sys.argv[1:]:
    s = SI(); s.SizeOfStruct = 88; s.MaxNameLen = 1000; o = C.c_uint64(); q = W.DWORD(); l = LI(); l.Size = C.sizeof(LI); d.SymFromAddr(H, base + int(a, 16), o, s); d.SymGetLineFromAddrW64(H, base + int(a, 16), q, l); print(a, s.Name.decode(), l.File, l.Line)
