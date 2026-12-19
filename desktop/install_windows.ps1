[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$ErrorActionPreference = "Stop"

$SourceDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$InstallDir = Join-Path $env:LOCALAPPDATA "Programs\Susumu"
$StartMenuShortcut = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Susumu.lnk"
$DesktopShortcut = Join-Path ([Environment]::GetFolderPath("Desktop")) "Susumu.lnk"

Write-Host "=== Cai dat Susumu Desktop ===" -ForegroundColor Cyan
Write-Host "Thu muc cai dat: $InstallDir"

function Find-Python {
    foreach ($cmd in @("python", "py")) {
        $found = Get-Command $cmd -ErrorAction SilentlyContinue
        if ($found) {
            try {
                $ver = & $found.Source -c "import sys; print(f'{sys.version_info[0]}.{sys.version_info[1]}'); raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" 2>$null
                if ($LASTEXITCODE -eq 0) {
                    $exe = & $found.Source -c "import sys; print(sys.executable)"
                    if (Test-Path $exe) { return $exe }
                }
            } catch {}
        }
    }
    return $null
}

$PythonExe = Find-Python
if (-not $PythonExe) {
    Write-Host "Chua co Python 3.10+. Dang cai dat Python 3.12 chinh thuc (co chu ky so)..." -ForegroundColor Yellow
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if ($winget) {
        & $winget.Source install -e --id Python.Python.3.12 --scope machine --accept-package-agreements --accept-source-agreements
        $env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path", "User")
        $PythonExe = Find-Python
    }
    if (-not $PythonExe) {
        throw "Khong tim thay Python 3.10+. Hay tai Python chinh thuc tai https://www.python.org/downloads/ roi chay lai Install-Susumu.cmd."
    }
}

Write-Host "Dung Python: $PythonExe"

# Dung Susumu cu neu dang chay
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" | Where-Object {
    $_.CommandLine -like "*Susumu*app.py*"
} | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
}

# Sao chep du lieu & ma nguon
New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
foreach ($sub in @("web", "data", "official_media", "desktop")) {
    $src = Join-Path $SourceDir $sub
    $dst = Join-Path $InstallDir $sub
    if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
    if (Test-Path $src) { Copy-Item -Recurse -Force $src $dst }
}
foreach ($file in @("susumu.ico", "uninstall_windows.ps1", "Uninstall-Susumu.cmd")) {
    $src = Join-Path $SourceDir $file
    if (Test-Path $src) { Copy-Item -Force $src (Join-Path $InstallDir $file) }
}

# Tao moi truong ao rieng (dung pythonw.exe co chu ky so goc)
$VenvDir = Join-Path $InstallDir ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$VenvPythonw = Join-Path $VenvDir "Scripts\pythonw.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "Dang tao moi truong Python rieng cho Susumu..."
    & $PythonExe -m venv $VenvDir
}

Write-Host "Dang cai dat cac thu vien giao dien (pywebview, pystray, fastapi, edge-tts)..."
& $VenvPython -m pip install --upgrade pip -q
& $VenvPython -m pip install -r (Join-Path $InstallDir "desktop\requirements.txt") -q

if (-not (Test-Path $VenvPythonw)) { $VenvPythonw = $VenvPython }
$AppPy = Join-Path $InstallDir "desktop\app.py"
$IconPath = Join-Path $InstallDir "susumu.ico"

# Tao shortcut Start Menu & Desktop
$WshShell = New-Object -ComObject WScript.Shell
foreach ($lnkPath in @($StartMenuShortcut, $DesktopShortcut)) {
    $sc = $WshShell.CreateShortcut($lnkPath)
    $sc.TargetPath = $VenvPythonw
    $sc.Arguments = "`"$AppPy`""
    $sc.WorkingDirectory = $InstallDir
    if (Test-Path $IconPath) { $sc.IconLocation = "$IconPath,0" }
    $sc.Description = "Susumu - Hoc tieng Nhat N5-N1"
    $sc.Save()
}

# Dang ky trong Windows Settings -> Apps (Uninstall)
$UninstallKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Susumu"
New-Item -Path $UninstallKey -Force | Out-Null
Set-ItemProperty -Path $UninstallKey -Name "DisplayName" -Value "Susumu - Học tiếng Nhật"
Set-ItemProperty -Path $UninstallKey -Name "DisplayVersion" -Value "1.1.0"
Set-ItemProperty -Path $UninstallKey -Name "Publisher" -Value "Susumu"
Set-ItemProperty -Path $UninstallKey -Name "InstallLocation" -Value $InstallDir
Set-ItemProperty -Path $UninstallKey -Name "DisplayIcon" -Value $IconPath
Set-ItemProperty -Path $UninstallKey -Name "UninstallString" -Value "cmd /c `"$InstallDir\Uninstall-Susumu.cmd`""
Set-ItemProperty -Path $UninstallKey -Name "NoModify" -Value 1 -Type DWord
Set-ItemProperty -Path $UninstallKey -Name "NoRepair" -Value 1 -Type DWord

Write-Host ""
Write-Host "Cai dat thanh cong! Dang mo Susumu..." -ForegroundColor Green
Start-Process -FilePath $VenvPythonw -ArgumentList "`"$AppPy`"" -WorkingDirectory $InstallDir
Start-Sleep -Seconds 2
