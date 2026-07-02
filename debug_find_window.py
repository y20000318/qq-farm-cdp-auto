import ctypes
from ctypes import wintypes
user32 = ctypes.windll.user32
EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [EnumWindowsProc, wintypes.LPARAM]
user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int
user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetWindowRect.restype = wintypes.BOOL
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL

def get_text(hwnd):
    l = user32.GetWindowTextLengthW(hwnd)
    if l == 0: return ''
    buf = ctypes.create_unicode_buffer(l+1)
    user32.GetWindowTextW(hwnd, buf, l+1)
    return buf.value

RECT = wintypes.RECT
titles = []
def cb(hwnd, _):
    if user32.IsWindowVisible(hwnd):
        t = get_text(hwnd)
        if t and ('QQ' in t or '农场' in t or '经典' in t):
            r = RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            w, h = r.right-r.left, r.bottom-r.top
            if w > 200 and h > 200:
                titles.append((hwnd, t, w, h))
    return True

user32.EnumWindows(EnumWindowsProc(cb), 0)
for hwnd, t, w, h in titles:
    print(f'HWND={hwnd:#x} {w}x{h} "{t}"')
