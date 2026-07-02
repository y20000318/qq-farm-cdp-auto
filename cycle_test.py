# -*- coding: utf-8 -*-
"""
cycle_test.py - 关闭 → 重启 QQ 农场小程序
流程：查找窗口 → 关闭 → 等待消失 → 等10秒 → 重新打开 → 等窗口出现 → 等5秒 → 最小化
"""
import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
import ctypes
import time
import subprocess
import os
from ctypes import wintypes

SHORTCUT_PATH = r"C:\Users\YanFuJie\Desktop\QQ经典农场-QQ小程序.lnk"
WAIT_AFTER_CLOSE = 5   # 关闭后等5秒再启动
WAIT_FOR_OPEN = 20     # 打开后等待窗口出现的秒数
WAIT_BEFORE_MINIMIZE = 10  # 窗口出现后等10秒再最小化

# ============= Win32 API =============
user32 = ctypes.windll.user32

EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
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
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.ShowWindow.restype = wintypes.BOOL
user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.SendMessageW.restype = ctypes.c_int
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.PostMessageW.restype = ctypes.c_bool
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.SetForegroundWindow.restype = wintypes.BOOL

WM_SYSCOMMAND = 0x0112
SC_CLOSE = 0xF060
SW_MINIMIZE = 6
SW_RESTORE = 9

RECT = wintypes.RECT


def get_text(hwnd):
    l = user32.GetWindowTextLengthW(hwnd)
    if l == 0:
        return ""
    buf = ctypes.create_unicode_buffer(l + 1)
    user32.GetWindowTextW(hwnd, buf, l + 1)
    return buf.value


def get_rect(hwnd):
    r = RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r


def get_qq_pids():
    """获取所有 QQ.exe 的 PID"""
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-Process -Name 'QQ' | Select-Object -ExpandProperty Id"],
            capture_output=True, text=True, timeout=5
        )
        return [int(x.strip()) for x in r.stdout.strip().split("\n") if x.strip().isdigit()]
    except Exception:
        return []


def find_qq_windows(pids):
    """查找所有 QQ 经典农场相关窗口（含最小化状态）"""
    wins = []

    def cb(hwnd, _):
        pid_val = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid_val))
        if pid_val.value not in pids:
            return True
        title = get_text(hwnd)
        if "QQ经典农场" not in title:
            return True
        is_minimized = bool(user32.IsIconic(hwnd))
        r = get_rect(hwnd)
        w, h = r.right - r.left, r.bottom - r.top
        # 最小化窗口的 rect 是 -32000 级别，尺寸无意义
        # 用标题匹配 + PID 匹配即可，不靠尺寸过滤最小化窗口
        wins.append({
            "hwnd": hwnd,
            "pid": pid_val.value,
            "title": title,
            "w": max(w, 0),
            "h": max(h, 0),
            "rect": r,
            "is_minimized": is_minimized,
        })
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    # 优先非最小化的大窗口，其次最小化的窗口
    wins.sort(key=lambda x: (not x["is_minimized"], x["w"] * x["h"]), reverse=True)
    return wins


def send_close(hwnd):
    """恢复窗口到前台，再 SendMessage(SC_CLOSE)，多种方式确保关闭"""
    # 1. 如果最小化了，先恢复
    if user32.IsIconic(hwnd):
        print(f"    窗口处于最小化状态，先恢复...")
        user32.ShowWindow(hwnd, SW_RESTORE)
        time.sleep(0.5)
    
    # 2. 提到前台
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.3)
    
    r = get_rect(hwnd)
    print(f"    窗口 rect=({r.left},{r.top})-({r.right},{r.bottom}) size={r.right-r.left}x{r.bottom-r.top}")
    
    # 3. 先 PostMessage 再 SendMessage，双保险
    print(f"    发送 PostMessage(SC_CLOSE)...")
    user32.PostMessageW(hwnd, WM_SYSCOMMAND, SC_CLOSE, 0)
    time.sleep(0.2)
    print(f"    发送 SendMessage(SC_CLOSE)...")
    result = user32.SendMessageW(hwnd, WM_SYSCOMMAND, SC_CLOSE, 0)
    print(f"    SendMessage 返回值: {result}")
    return result != 0


def wait_window_gone(pids, timeout=15):
    """等待 QQ 相关窗口消失"""
    start = time.time()
    while time.time() - start < timeout:
        wins = find_qq_windows(pids)
        if not wins:
            return True
        time.sleep(0.5)
    return False


def wait_window_appear(timeout=25):
    """等待窗口出现（启动后轮询查找）"""
    start = time.time()
    while time.time() - start < timeout:
        pids = get_qq_pids()
        wins = find_qq_windows(pids)
        if wins:
            return wins[0]
        time.sleep(0.5)
    return None


def launch_shortcut():
    """通过 PowerShell 启动快捷方式"""
    if not os.path.exists(SHORTCUT_PATH):
        print(f"  ❌ 快捷方式不存在: {SHORTCUT_PATH}")
        return False
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f'Start-Process -FilePath (Get-Item -Path "{SHORTCUT_PATH}").FullName'],
            capture_output=True, timeout=10
        )
        return True
    except Exception as e:
        print(f"  ❌ 启动失败: {e}")
        return False


def main():
    print("=" * 50)
    print("QQ 经典农场 — 重启测试")
    print("=" * 50)

    # === 阶段1：查找窗口 ===
    print("\n[阶段1] 查找窗口...")
    pids = get_qq_pids()
    print(f"  QQ PIDs: {pids}")

    wins = find_qq_windows(pids)
    # 匹配到的窗口（含最小化状态）
    print(f"  匹配窗口数: {len(wins)}")
    for w in wins:
        tag = " [最小化]" if w.get("is_minimized") else ""
        print(f"    HWND={w['hwnd']:#x} {w['w']}x{w['h']} '{w['title']}'{tag}")
    
    if not wins:
        print("  ⚠️ 未找到窗口（小程序可能未打开），但继续...")
        target_win = None
    else:
        target_win = wins[0]  # 第一个就是最佳候选
        tag = " [最小化]" if target_win.get("is_minimized") else ""
        print(f"  目标窗口: PID={target_win['pid']} HWND={target_win['hwnd']:#x} "
              f"size={target_win['w']}x{target_win['h']} title='{target_win['title']}'{tag}")

    # === 阶段2：关闭 ===
    print("\n[阶段2] 关闭窗口...")
    if target_win:
        ok = send_close(target_win["hwnd"])
        print(f"  发送结果: {'成功' if ok else '失败（返回值0）'}")
    else:
        print("  跳过（无目标窗口）")

    # 等待窗口消失
    print(f"\n[阶段3] 等待窗口关闭（最多 20s）...")
    gone = wait_window_gone(pids, timeout=20)
    print(f"  窗口消失: {'✅ 是' if gone else '❌ 否（仍在运行）'}")

    pids_after = get_qq_pids()
    print(f"  当前 QQ PIDs: {pids_after}")

    # === 阶段4：等 10 秒 ===
    print(f"\n[阶段4] 等待 {WAIT_AFTER_CLOSE} 秒后启动...")
    for i in range(WAIT_AFTER_CLOSE, 0, -1):
        print(f"    {i}...", end="\r", flush=True)
        time.sleep(1)
    print(f"    等待结束    ")

    # === 阶段5：启动 ===
    print("\n[阶段5] 重新启动小程序...")
    launched = launch_shortcut()
    if not launched:
        print("  ❌ 启动失败")
        sys.exit(1)

    # === 阶段6：等待窗口出现 ===
    print(f"\n[阶段6] 等待窗口出现（最多 {WAIT_FOR_OPEN}s）...")
    new_win = wait_window_appear(timeout=WAIT_FOR_OPEN)

    if new_win:
        tag = " [最小化]" if new_win.get("is_minimized") else ""
        print(f"  ✅ 新窗口出现: PID={new_win['pid']} HWND={new_win['hwnd']:#x}{tag}")
        print(f"     尺寸={new_win['w']}x{new_win['h']} 标题='{new_win['title']}'")

        # === 阶段7：等 10 秒 ===
        print(f"\n[阶段7] 等待 {WAIT_BEFORE_MINIMIZE} 秒后最小化...")
        for i in range(WAIT_BEFORE_MINIMIZE, 0, -1):
            print(f"    {i}...", end="\r", flush=True)
            time.sleep(1)
        print(f"    等待结束    ")

        # === 阶段8：最小化 ===
        print("\n[阶段8] 最小化窗口到任务栏...")
        # 每次都重新查找窗口，确保句柄最新
        pids_latest = get_qq_pids()
        wins_latest = find_qq_windows(pids_latest)
        if wins_latest:
            target_hwnd = wins_latest[0]["hwnd"]
            print(f"  重新查找到窗口: HWND={target_hwnd:#x}")
        else:
            target_hwnd = new_win["hwnd"]
            print(f"  未重新找到窗口，使用旧句柄: HWND={target_hwnd:#x}")
        
        # 尝试多次最小化
        for attempt in range(3):
            # 先确保窗口可见（ShowWindow 恢复后再最小化有时更可靠）
            if user32.IsIconic(target_hwnd):
                print(f"  窗口已是最小化状态")
                break
            user32.ShowWindow(target_hwnd, SW_MINIMIZE)
            time.sleep(0.5)
            if user32.IsIconic(target_hwnd):
                print(f"  ✅ 第 {attempt+1} 次尝试最小化成功")
                break
            print(f"  第 {attempt+1} 次未成功，重试...")
        else:
            # 兜底：用 SW_FORCEMINIMIZE (11)
            print("  尝试 SW_FORCEMINIMIZE...")
            user32.ShowWindow(target_hwnd, 11)
            time.sleep(0.5)
            if user32.IsIconic(target_hwnd):
                print("  ✅ SW_FORCEMINIMIZE 成功")
            else:
                print("  ❌ 最小化失败")

        print(f"\n✅ 重启流程完成！")
        print(f"   新窗口 PID={new_win['pid']} HWND={new_win['hwnd']:#x}")
        print(f"   尺寸={new_win['w']}x{new_win['h']} 标题='{new_win['title']}'")
    else:
        print("\n⚠️ 未检测到新窗口，请手动确认是否已启动")


if __name__ == "__main__":
    main()
