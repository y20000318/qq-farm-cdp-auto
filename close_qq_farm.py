"""
close_qq_farm.py - 关闭 QQ 经典农场小程序窗口
使用 ctypes 调用 Win32 API（绕过中文编码问题）
支持：正常窗口 / 最小化窗口
"""
import ctypes
from ctypes import wintypes
import time
import subprocess
import sys

# ============= Win32 API 声明 =============
user32 = ctypes.windll.user32

EnumWindowsProc = ctypes.WINFUNCTYPE(
    wintypes.BOOL, wintypes.HWND, wintypes.LPARAM
)

user32.EnumWindows.argtypes = [EnumWindowsProc, wintypes.LPARAM]
user32.EnumWindows.restype = wintypes.BOOL

user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL

user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int

user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int

user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD

user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostMessageW.restype = wintypes.BOOL

user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.SendMessageW.restype = ctypes.c_int

user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetWindowRect.restype = wintypes.BOOL

user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsIconic.restype = wintypes.BOOL

user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.ShowWindow.restype = wintypes.BOOL

# ============= 常量 =============
WM_CLOSE = 0x0010
WM_SYSCOMMAND = 0x0112
SC_CLOSE = 0xF060
SW_RESTORE = 9
SW_SHOW = 5


class WINDOWINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcWindow", wintypes.RECT),
        ("rcClient", wintypes.RECT),
        ("dwStyle", wintypes.DWORD),
        ("dwExStyle", wintypes.DWORD),
        ("dwWindowStatus", wintypes.DWORD),
        ("cxWindowBorders", wintypes.UINT),
        ("cyWindowBorders", wintypes.UINT),
        ("atomWindowType", wintypes.ATOM),
        ("wCreatorVersion", wintypes.WORD),
    ]


user32.GetWindowInfo.argtypes = [wintypes.HWND, ctypes.POINTER(WINDOWINFO)]
user32.GetWindowInfo.restype = wintypes.BOOL


def get_window_text(hwnd):
    """获取窗口标题（Unicode）"""
    length = user32.GetWindowTextLengthW(hwnd)
    if length == 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def get_window_rect(hwnd):
    """获取窗口屏幕坐标"""
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return rect


def find_qq_windows():
    """查找所有 QQ 进程相关的可见窗口"""
    results = []

    def callback(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True

        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

        # 只找 QQ 进程（通过标题关键词过滤，不需要中文）
        title = get_window_text(hwnd)
        # 不做标题过滤，只按 PID 找（避免中文编码）
        results.append({
            "hwnd": hwnd,
            "pid": pid.value,
            "title": title,
            "is_minimized": bool(user32.IsIconic(hwnd)),
        })
        return True

    user32.EnumWindows(EnumWindowsProc(callback), 0)
    return results


def get_qq_pids():
    """获取 QQ 进程 PIDs"""
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-Process -Name 'QQ' | Select-Object -ExpandProperty Id"],
            capture_output=True, text=True, timeout=5
        )
        pids = [int(line.strip()) for line in result.stdout.strip().split("\n") if line.strip().isdigit()]
        return pids
    except Exception as e:
        print(f"获取QQ进程失败: {e}")
        return []


def close_by_hwnd(hwnd):
    """通过句柄关闭窗口（SW_RESTORE → WM_SYSCOMMAND SC_CLOSE）"""
    # 如果最小化，先恢复
    if user32.IsIconic(hwnd):
        print(f"  窗口已最小化，正在恢复...")
        user32.ShowWindow(hwnd, SW_RESTORE)
        time.sleep(0.5)

    # 获取窗口坐标，计算关闭按钮位置
    rect = get_window_rect(hwnd)
    width = rect.right - rect.left
    height = rect.bottom - rect.top

    print(f"  窗口位置: ({rect.left}, {rect.top}) - ({rect.right}, {rect.bottom})")
    print(f"  尺寸: {width} x {height}")

    # 关闭按钮位于标题栏右上角
    # Windows 标准窗口：标题栏高度约 31px，关闭按钮位于距右边缘约 46px 处
    close_btn_x = rect.right - 46  # 关闭按钮中心 X
    close_btn_y = rect.top + 15    # 关闭按钮中心 Y（标题栏中间）

    print(f"  关闭按钮坐标: ({close_btn_x}, {close_btn_y})")

    # 先尝试 SendMessage(SC_CLOSE)
    result = user32.SendMessageW(hwnd, WM_SYSCOMMAND, SC_CLOSE, 0)
    print(f"  SendMessage(SC_CLOSE) result: {result} (0 = 未处理, non-zero = 已处理)")
    time.sleep(1.0)

    # 检查是否还在运行
    return result != 0


def close_by_postmessage(hwnd):
    """通过 PostMessage WM_CLOSE 关闭窗口"""
    result = user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
    print(f"  PostMessage(WM_CLOSE): {'成功' if result else '失败'}")
    return result


def main():
    print("=" * 50)
    print("QQ 经典农场窗口关闭工具")
    print("=" * 50)

    # 1. 获取所有 QQ 进程 PIDs
    qq_pids = get_qq_pids()
    print(f"\n[1] QQ 进程 PIDs: {qq_pids}")
    if not qq_pids:
        print("未找到 QQ 进程！")
        sys.exit(1)

    # 2. 找 QQ 进程下的所有窗口
    all_windows = find_qq_windows()
    print(f"\n[2] QQ 相关窗口 ({len(all_windows)} 个):")
    for w in all_windows:
        minimized = " [最小化]" if w["is_minimized"] else ""
        print(f"    PID={w['pid']:5d} HWND={w['hwnd']:8x} title='{w['title']}'{minimized}")

    # 3. 筛选最大窗口（很可能是小程序窗口）
    qq_windows = [w for w in all_windows if w["pid"] in qq_pids]
    if not qq_windows:
        print("未找到 QQ 相关窗口！")
        sys.exit(1)

    # 找最大/最可能的小程序窗口
    biggest = max(qq_windows, key=lambda w:
        (w["rect"].right - w["rect"].left) * (w["rect"].bottom - w["rect"].top)
        if hasattr(w, 'rect') else 0
    )

    # 重新计算尺寸
    def get_size(w):
        r = get_window_rect(w["hwnd"])
        return (r.right - r.left) * (r.bottom - r.top)

    biggest = max(qq_windows, key=get_size)
    rect = get_window_rect(biggest["hwnd"])

    print(f"\n[3] 目标窗口:")
    print(f"    PID={biggest['pid']} HWND={biggest['hwnd']} title='{biggest['title']}'")
    print(f"    尺寸: {rect.right - rect.left} x {rect.bottom - rect.top}")

    if biggest["title"] in ("", "QQ") or biggest["is_minimized"]:
        print("    ⚠️ 可能是 QQ 主窗口或已被最小化，尝试继续...")

    # 4. 关闭窗口
    print(f"\n[4] 尝试关闭窗口...")
    success = close_by_hwnd(biggest["hwnd"])

    if not success:
        print("  SendMessage 未生效，尝试 PostMessage...")
        close_by_postmessage(biggest["hwnd"])
        time.sleep(1)

    # 5. 验证
    print(f"\n[5] 验证结果...")
    still_open = user32.IsWindowVisible(biggest["hwnd"])
    print(f"    窗口仍可见: {still_open}")
    print(f"    结果: {'✅ 窗口已关闭' if not still_open else '❌ 窗口仍打开'}")


if __name__ == "__main__":
    main()
