# Opens the game if needed and checks that clicks can reach it. Two ways in:
#   run without arguments -> opens the game, then MFAAvalonia
#   -Notice, -Prepare     -> MFAAvalonia runs these before every connection (pretask)
# The game program itself needs no elevation; its launcher does, and passes it on to the game.
# Windows silently drops clicks from a normal program to an elevated one, so MFAAvalonia must match the game.
param([string]$ProcessName = 'Langrisser', [switch]$CheckOnly, [switch]$Prepare, [switch]$Notice, [string]$Options = '{}')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class GameToken {
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
    [DllImport("advapi32.dll", SetLastError = true)] static extern bool OpenProcessToken(IntPtr process, uint access, out IntPtr token);
    [DllImport("advapi32.dll", SetLastError = true)] static extern bool GetTokenInformation(IntPtr token, int kind, out int value, int size, out int needed);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr handle);
    // A normal process cannot read the token of an elevated one, so a refusal also means elevated.
    public static bool IsElevated(int pid) {
        IntPtr process = OpenProcess(0x1000, false, pid), token;
        if (process == IntPtr.Zero) return true;
        try {
            if (!OpenProcessToken(process, 8, out token)) return true;
            try {
                int value, needed;
                return !GetTokenInformation(token, 20, out value, 4, out needed) || value != 0;
            } finally { CloseHandle(token); }
        } finally { CloseHandle(process); }
    }
}
public static class GameWindow {
    [StructLayout(LayoutKind.Sequential)] public struct Box { public int L, T, R, B; }
    [StructLayout(LayoutKind.Sequential)] struct Screen { public int Size; public Box All, Work; public int Flags; }
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);
    [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr window, out Box box);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr window, out Box box);
    [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr window, int kind, out Box box, int size);
    [DllImport("user32.dll")] static extern IntPtr MonitorFromWindow(IntPtr window, int flags);
    [DllImport("user32.dll")] static extern bool GetMonitorInfo(IntPtr monitor, ref Screen screen);
    [DllImport("user32.dll")] static extern bool IsZoomed(IntPtr window);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr window);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr window, int how);
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr window, IntPtr after, int x, int y, int w, int h, uint flags);
    static string Shape(IntPtr window) { Box c; GetClientRect(window, out c); return c.R + "x" + c.B; }
    // Largest window with this shape that fits the screen. Leaves a window that already has the shape alone.
    public static string Fit(IntPtr window, double ratio) {
        try { SetThreadDpiAwarenessContext(new IntPtr(-4)); } catch (EntryPointNotFoundException) { }
        if (IsIconic(window)) { ShowWindow(window, 9); System.Threading.Thread.Sleep(800); }
        string before = Shape(window);
        Box c; GetClientRect(window, out c);
        if (c.B > 0 && Math.Abs((double)c.R / c.B - ratio) < 0.006) return before + " ok";
        if (IsZoomed(window)) { ShowWindow(window, 9); System.Threading.Thread.Sleep(800); }
        Box w, v; Screen s = new Screen(); s.Size = Marshal.SizeOf(s);
        GetClientRect(window, out c); GetWindowRect(window, out w);
        if (DwmGetWindowAttribute(window, 9, out v, 16) != 0) v = w;
        GetMonitorInfo(MonitorFromWindow(window, 2), ref s);
        // The frame that can be seen counts against the screen; the invisible border may hang over the edge.
        int maxW = s.Work.R - s.Work.L - (v.R - v.L - c.R), maxH = s.Work.B - s.Work.T - (v.B - v.T - c.B);
        int h = Math.Min(maxH, (int)(maxW / ratio)), k = (int)Math.Round(h * ratio);
        int width = k + (w.R - w.L - c.R), height = h + (w.B - w.T - c.B);
        int x = s.Work.L + (s.Work.R - s.Work.L - k) / 2 - (w.R - w.L - c.R) / 2, y = s.Work.T - (v.T - w.T);
        bool done = SetWindowPos(window, IntPtr.Zero, x, y, width, height, 0x14);
        System.Threading.Thread.Sleep(1200);
        return before + " -> " + Shape(window) + " " + done;
    }
}
'@

$title = 'MaaLangrisser'
$saved = Join-Path $PSScriptRoot 'game-path.txt'
$body = 'client\Langrisser.exe'
$launcher = 'Launcher\PDLauncher.exe'

# Messages follow the interface language.
$traditional = $false
try {
    $config = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'config\config.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    $traditional = $config.CurrentLanguage -eq 'zh-Hant'
} catch { }
function Pick($simplified, $other) { if ($traditional) { $other } else { $simplified } }
function Show-Message($text, $buttons = 'OK', $icon = 'Information') {
    $owner = New-Object System.Windows.Forms.Form -Property @{ TopMost = $true }
    try { [string][System.Windows.Forms.MessageBox]::Show($owner, $text, $title, $buttons, $icon) } finally { $owner.Dispose() }
}
function Get-Game { Get-Process -Name $ProcessName -ErrorAction SilentlyContinue | Select-Object -First 1 }

# Install folder: last known one, then the uninstall list, then shortcuts.
function Find-Folder {
    $found = @()
    if (Test-Path -LiteralPath $saved) { $found += (Get-Content -LiteralPath $saved -Encoding UTF8 -TotalCount 1) }
    foreach ($root in 'HKLM:\SOFTWARE', 'HKLM:\SOFTWARE\WOW6432Node', 'HKCU:\SOFTWARE') {
        Get-ItemProperty "$root\Microsoft\Windows\CurrentVersion\Uninstall\*" -ErrorAction SilentlyContinue |
            Where-Object { $_.DisplayName -match '夢幻模擬戰|Langrisser' } | ForEach-Object {
                if ($_.InstallLocation) { $found += $_.InstallLocation }
                if ($_.UninstallString) { $found += (Split-Path -Parent ($_.UninstallString -replace '^"([^"]+)".*$', '$1')) }
            }
    }
    $shell = New-Object -ComObject WScript.Shell
    foreach ($place in 'Desktop', 'CommonDesktopDirectory', 'Programs', 'CommonPrograms') {
        $dir = [Environment]::GetFolderPath($place)
        if (-not $dir) { continue }
        Get-ChildItem -LiteralPath $dir -Filter '*.lnk' -Recurse -ErrorAction SilentlyContinue | ForEach-Object {
            $target = $shell.CreateShortcut($_.FullName).TargetPath
            if ($target -match '\\(PDLauncher|Langrisser)\.exe$') { $found += (Split-Path -Parent (Split-Path -Parent $target)) }
        }
    }
    foreach ($folder in $found) {
        if (-not $folder) { continue }
        $folder = $folder.Trim().Trim('"').TrimEnd('\')
        if ((Test-Path -LiteralPath "$folder\$body") -or (Test-Path -LiteralPath "$folder\$launcher")) { return $folder }
    }
}

# True once the game window has stayed open for a while.
function Wait-Game($seconds) {
    $stable = 0
    for ($i = 0; $i -lt $seconds; $i++) {
        Start-Sleep -Seconds 1
        $game = Get-Game
        if ($game -and $game.MainWindowHandle -ne 0) { $stable++ } else { $stable = 0 }
        if ($stable -ge 8) { return $true }
        if (-not $game -and $i -ge 15) { return $false }
    }
    return [bool](Get-Game)
}

if ($CheckOnly) {
    "folder: $(Find-Folder)"
    $game = Get-Game
    if ($game) { "elevated: $([GameToken]::IsElevated($game.Id))" } else { 'not running' }
    exit
}

function Open-Game {
    $folder = Find-Folder
    $ready = $false
    if ($folder -and (Test-Path -LiteralPath "$folder\$body")) {
        try {
            Start-Process -FilePath "$folder\$body" -WorkingDirectory "$folder\client"
            $ready = Wait-Game 60
        } catch { }
    }
    if (-not $ready -and $folder -and (Test-Path -LiteralPath "$folder\$launcher")) {
        try {
            Start-Process -FilePath "$folder\$launcher" -WorkingDirectory "$folder\Launcher"
            # The launcher may be updating the game, so let the user decide when it is done.
            for ($i = 0; $i -lt 120 -and -not (Get-Game); $i++) { Start-Sleep -Seconds 1 }
        } catch { }
    }
    while (-not (Get-Game)) {
        $text = Pick '没有检测到游戏。请先打开梦幻模拟战，再点“重试”。' '沒有偵測到遊戲。請先開啟夢幻模擬戰，再點「重試」。'
        if ((Show-Message $text 'RetryCancel') -ne 'Retry') { return $false }
    }
    if ($folder) { [IO.File]::WriteAllText($saved, $folder, (New-Object System.Text.UTF8Encoding $true)) }
    return $true
}

function Start-Tool([bool]$elevated) {
    $start = @{ FilePath = (Join-Path $PSScriptRoot 'MFAAvalonia.exe'); WorkingDirectory = $PSScriptRoot }
    if ($elevated) { $start.Verb = 'RunAs' }
    Start-Process @start -ErrorAction Stop
}

# Shown once, and again whenever its text changes. The button stays locked for a few seconds.
function Confirm-Notice {
    $text = Pick "本项目在 GitHub 开源。`n`n开始前请核对勾选的任务。自动化工具可能违反游戏条款，有封号风险，请自行判断。" "本專案在 GitHub 開源。`n`n開始前請核對勾選的任務。自動化工具可能違反遊戲條款，有封號風險，請自行判斷。"
    $id = 'notice-4'
    $mark = Join-Path $PSScriptRoot 'config\notice-read.txt'
    if ((Test-Path -LiteralPath $mark) -and (Get-Content -LiteralPath $mark -TotalCount 1) -eq $id) { return $true }
    Add-Type -AssemblyName System.Drawing
    [System.Windows.Forms.Application]::EnableVisualStyles()
    $form = New-Object System.Windows.Forms.Form -Property @{
        Text = $title; ClientSize = '460,220'; StartPosition = 'CenterScreen'; TopMost = $true
        FormBorderStyle = 'FixedDialog'; MaximizeBox = $false; MinimizeBox = $false }
    $label = New-Object System.Windows.Forms.Label -Property @{
        Text = $text; Location = '24,24'; Size = '412,130'; Font = (New-Object System.Drawing.Font('Microsoft YaHei UI', 12)) }
    $link = $null
    $repoPath = Join-Path $PSScriptRoot 'project-url.txt'
    if (Test-Path -LiteralPath $repoPath -PathType Leaf) {
        $repo = ([string](Get-Content -LiteralPath $repoPath -TotalCount 1)).Trim()
        if ($repo -cmatch '\Ahttps://github\.com/[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+/?\z') {
            $headline, $message = $text -split "`n`n", 2
            $link = New-Object System.Windows.Forms.LinkLabel -Property @{
                Text = ($headline + (Pick ' 查看项目' ' 查看專案')); Location = '24,24'; Size = '412,28'; Font = $label.Font }
            $link.LinkArea = [System.Windows.Forms.LinkArea]::new($headline.Length + 1, $link.Text.Length - $headline.Length - 1)
            $link.Add_LinkClicked({ Start-Process -FilePath $repo })
            $label.Text = $message
            $label.Top = 62
            $label.Height = 96
        }
    }
    $ok = Pick '我已阅读' '我已閱讀'
    $script:left = 5
    $button = New-Object System.Windows.Forms.Button -Property @{
        Text = "$ok ($script:left)"; Location = '296,168'; Size = '140,36'; Enabled = $false; DialogResult = 'OK' }
    $timer = New-Object System.Windows.Forms.Timer -Property @{ Interval = 1000 }
    $timer.Add_Tick({
        $script:left--
        if ($script:left -le 0) { $timer.Stop(); $button.Enabled = $true; $button.Text = $ok } else { $button.Text = "$ok ($script:left)" }
    })
    $form.Controls.AddRange(@($label, $button))
    if ($link) { $form.Controls.Add($link) }
    $form.Add_Shown({ $timer.Start(); $form.Activate() })
    try { $read = $form.ShowDialog() -eq 'OK' }
    finally {
        $timer.Dispose()
        $form.Dispose()
    }
    if ($read) {
        [void](New-Item -ItemType Directory -Force -Path (Split-Path -Parent $mark))
        Set-Content -LiteralPath $mark -Value $id -Encoding ASCII
    }
    return $read
}

if ($Notice) {
    $turn = New-Object System.Threading.Mutex($false, 'Local\MaaLangrisser-Notice')
    try { [void]$turn.WaitOne(600000) } catch [System.Threading.AbandonedMutexException] { }
    try { if (Confirm-Notice) { exit 0 } else { exit 1 } } finally { try { $turn.ReleaseMutex() } catch { } }
}

# The tool knows one page shape, so every screen gets a window of that shape (as large as fits).
function Set-Shape {
    $done = try { [GameWindow]::Fit((Get-Game).MainWindowHandle, 1401 / 720) } catch { "failed: $_" }
    Add-Content -LiteralPath (Join-Path $PSScriptRoot 'logs\window.log') -Value "$(Get-Date -Format s) $done" -ErrorAction SilentlyContinue
}

if ($Prepare) {
    # Two tabs may connect at the same moment; only one of them may open the game.
    $turn = New-Object System.Threading.Mutex($false, 'Local\MaaLangrisser-Prepare')
    try { [void]$turn.WaitOne(300000) } catch [System.Threading.AbandonedMutexException] { }
    try {
        $auto = $true
        try { $auto = ($Options | ConvertFrom-Json).Launch_Auto -ne 'No' } catch { }
        if (-not (Get-Game)) {
            if (-not $auto) { exit 0 }
            if (-not (Open-Game)) { exit 1 }
        }
        $me = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
        if ($me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) -or -not [GameToken]::IsElevated((Get-Game).Id)) { Set-Shape; exit 0 }
        $text = Pick (@(
            '脚本需要以管理员身份运行，否则点击无效。', '',
            '原因：游戏现在带有管理员身份。官方启动器需要管理员权限，由它打开的游戏会继承这个身份，而 Windows 会拦截普通程序对它的点击。', '',
            '点“确定”：以管理员身份重开脚本。重开后请再点一次“开始任务”。', '',
            '不想用管理员身份：',
            '· 关掉游戏，直接点“开始任务”，由脚本打开游戏（不经过启动器）；',
            '· 或改用模拟器，它不受这个限制（模拟器目前未实测）。') -join "`n") (@(
            '腳本需要以系統管理員身分執行，否則點擊無效。', '',
            '原因：遊戲現在帶有系統管理員身分。官方啟動器需要系統管理員權限，由它開啟的遊戲會繼承這個身分，而 Windows 會攔截一般程式對它的點擊。', '',
            '點「確定」：以系統管理員身分重開腳本。重開後請再點一次「開始任務」。', '',
            '不想用系統管理員身分：',
            '· 關掉遊戲，直接點「開始任務」，由腳本開啟遊戲（不經過啟動器）；',
            '· 或改用模擬器，它不受這個限制（模擬器目前未實測）。') -join "`n")
        if ((Show-Message $text 'OKCancel' 'Warning') -ne 'OK') { exit 1 }
        $tool = Join-Path $PSScriptRoot 'MFAAvalonia.exe'
        Get-Process -Name MFAAvalonia -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $tool } | ForEach-Object {
            [void]$_.CloseMainWindow()
            if (-not $_.WaitForExit(5000)) { $_.Kill(); [void]$_.WaitForExit(5000) }
        }
        try { Start-Tool $true } catch { Start-Tool $false }
        exit 1
    } finally { try { $turn.ReleaseMutex() } catch { } }
}

if (-not (Get-Game) -and -not (Open-Game)) { exit }
$elevated = [GameToken]::IsElevated((Get-Game).Id)
try { Start-Tool $elevated }
catch {
    $why = if ($elevated) { "`n" + (Pick '游戏正以管理员身份运行，脚本也需要管理员身份才能点击。' '遊戲正以系統管理員身分執行，腳本也需要系統管理員身分才能點擊。') } else { '' }
    [void](Show-Message ((Pick '没有启动。' '沒有啟動。') + "$why`n`n$($_.Exception.Message)") 'OK' 'Warning')
}
