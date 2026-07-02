"""
open_qq_farm.py - 启动 QQ 经典农场小程序
使用桌面快捷方式 + 等待窗口出现
"""
import ctypes
import time
import subprocess
import sys
from ctypes import wintypes

SHORTCUT_PATH = r"C:\Users\YanFuJie\Desktop\QQ经典农场-QQ小程序.lnk"

# ============= Win32 API =============
user32 = ctypes.windll.user32

EnumWindowsProc = ctypes.WINFUNCTYPE(
    wintypes.BOOL, wintypes.HWND, wintypes.LPARAM
)
user32.EnumWindows.argtypes = [EnumWindowsProc, wintypes.LPARAM]
user32.EnumWindows.restype = wintypes.BOOL

user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.IsWindowVisible.restype = wintypes.BOOL

user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
user32.GetWindowTextLengthW.restype = ctypes.c_int

user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowTextW.restype = ctypes.c_int

user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD

user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetWindowRect.restype = wintypes.BOOL

user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsIconic.restype = wintypes.BOOL

WM_CLOSE = 0x0010
WM_SYSCOMMAND = 0x0112
SC_CLOSE = 0xF060
SW_MINIMIZE = 6


def get_window_text(hwnd):
    length = user32.GetWindowTextLengthW(hwnd)
    if length == 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def get_window_rect(hwnd):
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return rect


def find_windows_by_pid(pid):
    """查找指定 PID 的所有可见窗口"""
    results = []

    def callback(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        this_pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(this_pid))
        if this_pid.value == pid:
            rect = get_window_rect(hwnd)
            w, h = rect.right - rect.left, rect.bottom - rect.top
            results.append({
                "hwnd": hwnd,
                "title": get_window_text(hwnd),
                "width": w,
                "height": h,
                "rect": rect,
            })
        return True

    user32.EnumWindows(EnumWindowsProc(callback), 0)
    return results


def wait_for_window(lookup_pid, timeout=15):
    """等待指定 PID 的窗口出现"""
    start = time.time()
    while time.time() - start < timeout:
        wins = find_windows_by_pid(lookup_pid)
        # 找最大的那个窗口（通常是主小程序窗口）
        if wins:
            biggest = max(wins, key=lambda w: w["width"] * w["height"])
            if biggest["width"] > 200 and biggest["height"] > 200:
                return biggest
        time.sleep(0.5)
    return None


def main():
    print("=" * 50)
    print("QQ 经典农场 - 启动工具")
    print("=" * 50)

    # 检查快捷方式是否存在
    import os
    if not os.path.exists(SHORTCUT_PATH):
        print(f"❌ 快捷方式不存在: {SHORTCUT_PATH}")
        sys.exit(1)
    print(f"✅ 快捷方式: {SHORTCUT_PATH}")

    # 启动前检查是否已有 QQ 农场在运行
    print("\n[1] 检查当前状态...")
    existing = find_windows_by_pid(0)  # 先找所有窗口
    # 实际上我们需要用别的方法，这里简化处理
    print("    准备启动...")

    # 启动快捷方式
    print(f"\n[2] 启动小程序...")
    try:
        proc = subprocess.Popen(
            ["powershell", "-NoProfile", "-Command",
             f'Start-Process -FilePath ([System.IO.FileInfo]::new("{SHORTCUT_PATH}").FullName)'],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        proc.wait()
        print("    Start-Process 已调用")
    except Exception as e:
        print(f"    ❌ 启动失败: {e}")
        sys.exit(1)

    # 等待窗口出现（通过轮询 QQ 进程）
    print("\n[3] 等待小程序窗口出现...")
    time.sleep(2)  # 先等小程序加载

    # 找 QQ 进程 PID
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "Get-Process -Name 'QQ' | Select-Object -ExpandProperty Id"],
        capture_output=True, text=True, timeout=5
    )
    pids = [int(l.strip()) for l in result.stdout.strip().split("\n") if l.strip().isdigit()]
    print(f"    QQ PIDs: {pids}")

    # 等待窗口出现
    found = None
    for pid in pids:
        print(f"    检查 PID {pid}...")
        win = wait_for_window(pid, timeout=15)
        if win:
            found = (pid, win)
            break

    if found:
        pid, win = found
        time.sleep(0.5)
        minimized = user32.ShowWindow(win["hwnd"], SW_MINIMIZE)
        print(f"\n✅ 小程序启动成功！")
        print(f"   PID={pid}")
        print(f"   窗口 HWND={win['hwnd']:#x}")
        print(f"   尺寸={win['width']} x {win['height']}")
        print(f"   标题='{win['title']}'")
        print(f"   位置=({win['rect'].left}, {win['rect'].top})")
        print(f"   最小化到任务栏: {'✅' if minimized else '⚠️'}")
    else:
        print("\n⚠️ 未检测到窗口，但小程序可能已在后台启动")
        print("   请手动检查桌面")


if __name__ == "__main__":
    main()
