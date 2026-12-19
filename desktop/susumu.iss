; Script Inno Setup tao bo cai dat Susumu-Setup.exe

[Setup]
AppId={{9E5C7C4B-4F3A-4C6C-9D81-7F6E54D0B2A1}
AppName=Susumu — Học tiếng Nhật
AppVersion=1.2.2
AppPublisher=Susumu
AppPublisherURL=https://github.com/tungtt2012/susumu-desktop
DefaultDirName={localappdata}\Programs\Susumu
DefaultGroupName=Susumu
PrivilegesRequired=lowest
WizardStyle=modern
Compression=lzma2/fast
SolidCompression=yes
SetupIconFile={#IcoPath}
UninstallDisplayIcon={app}\Susumu.exe
OutputDir={#OutDir}
OutputBaseFilename=Susumu-Setup
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Tạo biểu tượng trên Desktop"; GroupDescription: "Tùy chọn:"
Name: "autostart"; Description: "Khởi động cùng Windows (chạy ngầm để nhắc học)"; GroupDescription: "Tùy chọn:"; Flags: unchecked

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Susumu"; Filename: "{app}\Susumu.exe"
Name: "{autodesktop}\Susumu"; Filename: "{app}\Susumu.exe"; Tasks: desktopicon
Name: "{autoprograms}\Gỡ cài đặt Susumu"; Filename: "{uninstallexe}"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Susumu"; ValueData: """{app}\Susumu.exe"""; Tasks: autostart; Flags: uninsdeletevalue

[Run]
Filename: "{app}\Susumu.exe"; Description: "Mở Susumu ngay"; Flags: nowait postinstall skipifsilent
