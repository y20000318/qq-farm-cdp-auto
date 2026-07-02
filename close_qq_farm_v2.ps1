# Test UI Automation + fallback methods to close QQ Farm window
# Method 1: .NET UI Automation (most reliable)
# Method 2: SendMessage(WM_SYSCOMMAND, SC_CLOSE)
# Method 3: Taskkill

Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Win32 {
    [DllImport("user32.dll")]
    public static extern bool EnumWindows(EnumWindowsProc lpEnumFunc, IntPtr lParam);
    public delegate bool EnumWindowsProc(IntPtr hWnd, IntPtr lParam);
    [DllImport("user32.dll")]
    public static extern bool IsWindowVisible(IntPtr hWnd);
    [DllImport("user32.dll")]
    public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint lpdwProcessId);
    [DllImport("user32.dll")]
    public static extern bool PostMessage(IntPtr hWnd, uint Msg, IntPtr wParam, IntPtr lParam);
    [DllImport("user32.dll")]
    public static extern IntPtr SendMessage(IntPtr hWnd, uint Msg, IntPtr wParam, IntPtr lParam);
    [DllImport("user32.dll")]
    public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
    [StructLayout(LayoutKind.Sequential)]
    public struct RECT { public int Left, Top, Right, Bottom; }
    public const uint WM_CLOSE = 0x0010;
    public const uint WM_SYSCOMMAND = 0x0112;
    public const uint SC_CLOSE = 0xF060;
}
"@

$qqProc = Get-Process -Name "QQ" -ErrorAction SilentlyContinue
if (-not $qqProc) {
    Write-Host "NO_QQ_PROCESS"
    exit
}

$targetPid = $qqProc.Id
$targetHwnd = [IntPtr]::Zero

# Find visible window for QQ process
$cb = { param($h, $p)
    $pid2 = [uint32]0
    [void][Win32]::GetWindowThreadProcessId($h, [ref]$pid2)
    if ($pid2 -eq $script:targetPid -and [Win32]::IsWindowVisible($h)) {
        $script:targetHwnd = $h
        return $false
    }
    $true
}
[void][Win32]::EnumWindows($cb, [IntPtr]::Zero)

if ($targetHwnd -eq [IntPtr]::Zero) {
    Write-Host "NO_WINDOW_FOUND"
    exit
}

Write-Host "Found window: handle=$targetHwnd PID=$targetPid"

# === Method 1: Try .NET UI Automation ===
Write-Host "Trying Method 1: .NET UI Automation..."
try {
    Add-Type -AssemblyName UIAutomationClient
    Add-Type -AssemblyName UIAutomationTypes
    $element = [System.Windows.Automation.AutomationElement]::FromHandle($targetHwnd)
    if ($element) {
        $pattern = $element.GetCurrentPattern([System.Windows.Automation.WindowPattern]::Pattern)
        if ($pattern) {
            $pattern.Close()
            Write-Host "RESULT: UI Automation Close() succeeded"
            exit 0
        }
        Write-Host "No WindowPattern available, trying CloseButton..."
        # Try to find and click the close button
        $condition = New-Object System.Windows.Automation.PropertyCondition(
            [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
            [System.Windows.Automation.ControlType]::Button
        )
        $closeBtn = $element.FindFirst([System.Windows.Automation.TreeScope]::Descendants, $condition)
        if ($closeBtn) {
            $invokePattern = $closeBtn.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern)
            if ($invokePattern) {
                $invokePattern.Invoke()
                Write-Host "RESULT: CloseButton.Invoke() succeeded"
                exit 0
            }
        }
    }
} catch {
    Write-Host "UI Automation failed: $_"
}

# === Method 2: Try SendMessage(SC_CLOSE) ===
Write-Host "Trying Method 2: SendMessage(WM_SYSCOMMAND, SC_CLOSE)..."
$result = [Win32]::SendMessage($targetHwnd, [Win32]::WM_SYSCOMMAND, [IntPtr][Win32]::SC_CLOSE, [IntPtr]::Zero)
Write-Host "SendMessage result: $result (non-zero = handled)"

Start-Sleep -Seconds 2
$stillAlive = Get-Process -Id $targetPid -ErrorAction SilentlyContinue
if (-not $stillAlive) {
    Write-Host "RESULT: Process terminated after SC_CLOSE"
    exit 0
}

# === Method 3: Try PostMessage WM_CLOSE ===
Write-Host "Trying Method 3: PostMessage(WM_CLOSE)..."
[void][Win32]::PostMessage($targetHwnd, [Win32]::WM_CLOSE, [IntPtr]::Zero, [IntPtr]::Zero)
Start-Sleep -Seconds 2
$stillAlive = Get-Process -Id $targetPid -ErrorAction SilentlyContinue
if (-not $stillAlive) {
    Write-Host "RESULT: Process terminated after WM_CLOSE"
    exit 0
}

Write-Host "RESULT: All methods failed - window still open"
exit 1
