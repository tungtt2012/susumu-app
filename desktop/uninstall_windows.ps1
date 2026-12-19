[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$InstallDir = Join-Path $env:LOCALAPPDATA "Programs\Susumu"
$UserDataDir = Join-Path $env:LOCALAPPDATA "Susumu"
$StartMenuShortcut = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Susumu.lnk"
$DesktopShortcut = Join-Path ([Environment]::GetFolderPath("Desktop")) "Susumu.lnk"

Write-Host "=== Go cai dat Susumu Desktop ===" -ForegroundColor Cyan

Get-CimInstance Win32_Process -Filter "Name='pythonw.exe' OR Name='python.exe'" | Where-Object {
    $_.CommandLine -like "*Susumu*app.py*"
} | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
}

foreach ($lnk in @($StartMenuShortcut, $DesktopShortcut)) {
    if (Test-Path $lnk) { Remove-Item -Force $lnk }
}

$RunKey = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Run"
Remove-ItemProperty -Path $RunKey -Name "Susumu" -ErrorAction SilentlyContinue
Remove-Item -Path "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Susumu" -Recurse -Force -ErrorAction SilentlyContinue

if (Test-Path $InstallDir) {
    Remove-Item -Recurse -Force $InstallDir -ErrorAction SilentlyContinue
}

if (Test-Path $UserDataDir) {
    $ans = Read-Host "Xoa luon du lieu audio & tien trinh hoc tai $UserDataDir? (y/N)"
    if ($ans -eq "y" -or $ans -eq "Y") {
        Remove-Item -Recurse -Force $UserDataDir -ErrorAction SilentlyContinue
    }
}

Write-Host "Da go cai dat Susumu xong." -ForegroundColor Green
Start-Sleep -Seconds 2
