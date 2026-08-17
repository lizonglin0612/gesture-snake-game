# ============================================================
#   手势贪吃蛇 - 一键启动脚本 (Windows PowerShell 版)
#   功能: 检测 Python / 装依赖 (清华源) / 启动游戏
#   使用: 右键 run.ps1 → "使用 PowerShell 运行"
# ============================================================

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "   手势识别贪吃蛇  -  一键启动" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""

# ---- 1. 检测 Python ----
try {
    $pyVer = python --version 2>&1
    Write-Host "[1/3] Python 已就绪: $pyVer" -ForegroundColor Green
}
catch {
    Write-Host "[ERROR] 未检测到 Python!" -ForegroundColor Red
    Write-Host ""
    Write-Host "请先安装 Python 3.8 或更高版本,并确保勾选 ""Add Python to PATH"""
    Write-Host "下载地址: https://www.python.org/downloads/"
    Write-Host ""
    pause
    exit 1
}
Write-Host ""

# ---- 2. 检测依赖 ----
$cv2_ok = $false
try {
    python -c "import cv2, mediapipe, numpy" 2>$null
    if ($LASTEXITCODE -eq 0) { $cv2_ok = $true }
} catch { }

if ($cv2_ok) {
    Write-Host "[2/3] 依赖已安装,跳过安装步骤" -ForegroundColor Green
}
else {
    Write-Host "[2/3] 首次运行,正在通过清华源安装依赖..." -ForegroundColor Yellow
    Write-Host "      (国内网络大概 1-2 分钟,海外会自动尝试默认源)" -ForegroundColor Yellow
    Write-Host ""

    $tsinghua = "https://pypi.tuna.tsinghua.edu.cn/simple"
    $mirrors = @(
        @{ name = "清华"; url = "https://pypi.tuna.tsinghua.edu.cn/simple" },
        @{ name = "阿里"; url = "https://mirrors.aliyun.com/pypi/simple" },
        @{ name = "腾讯"; url = "https://mirrors.cloud.tencent.com/pypi/simple" },
        @{ name = "豆瓣"; url = "https://pypi.doubanio.com/simple" },
        @{ name = "默认"; url = "" }
    )

    $installed = $false
    foreach ($m in $mirrors) {
        $label = if ($m.url) { "$($m.name)源" } else { "默认 PyPI" }
        Write-Host "  -> 尝试 $($label)..." -ForegroundColor DarkGray
        try {
            $pipArgs = @("install", "--upgrade", "pip", "--timeout", "60", "--disable-pip-version-check")
            if ($m.url) { $pipArgs += @("-i", $m.url) }
            & python -m pip @pipArgs 2>$null | Out-Null
            if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed" }

            $reqArgs = @("install", "-r", "requirements.txt", "--upgrade", "--timeout", "60", "--disable-pip-version-check")
            if ($m.url) { $reqArgs += @("-i", $m.url) }
            & python -m pip @reqArgs 2>$null | Out-Null
            if ($LASTEXITCODE -ne 0) { throw "install failed" }

            # 验证
            & python -c "import cv2, mediapipe, numpy" 2>$null
            if ($LASTEXITCODE -eq 0) {
                $installed = $true
                Write-Host "  [OK] $($label)安装成功" -ForegroundColor Green
                break
            }
        } catch {
            Write-Host "  [FAIL] $($label)失败,尝试下一个..." -ForegroundColor DarkYellow
        }
    }

    if (-not $installed) {
        Write-Host ""
        Write-Host "[ERROR] 所有源都安装失败!" -ForegroundColor Red
        Write-Host ""
        Write-Host "请手动执行以下命令之一:"
        Write-Host "  pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple"
        Write-Host "  pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple"
        Write-Host ""
        pause
        exit 1
    }
    Write-Host ""
}
Write-Host ""

# ---- 3. 启动游戏 ----
Write-Host "[3/3] 启动游戏..." -ForegroundColor Cyan
Write-Host "      操作: r=重开  q=退出(需先点窗口获得焦点)" -ForegroundColor DarkGray
Write-Host "      死后可张开五指 0.5 秒自动重开" -ForegroundColor DarkGray
Write-Host ""

try {
    & python snake_game.py
}
catch {
    Write-Host ""
    Write-Host "[ERROR] 游戏异常退出: $_" -ForegroundColor Red
    Write-Host ""
    Write-Host "常见原因:" -ForegroundColor Yellow
    Write-Host "  - 摄像头被其他程序占用 (微信/QQ/Zoom)"
    Write-Host "  - Windows 隐私设置里没允许桌面应用访问摄像头"
    Write-Host "  - 依赖版本不对 (本项目要求 mediapipe==0.10.14)"
    Write-Host ""
    Write-Host "详细排查请看 README.md 的 ""常见问题"" 章节"
    Write-Host ""
}

pause
