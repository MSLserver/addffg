#define MyAppName "MultiCoin Web Miner"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Local User"
[Setup]
AppId={{8BFDAD4D-6D7D-4F8A-9C0C-74D95BC8A2D1}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\MultiCoin Web Miner
DefaultGroupName={#MyAppName}
OutputDir=dist
OutputBaseFilename=MultiCoin-Web-Miner-Setup
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
[Files]
Source: "{#SourcePath}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion; Excludes: ".venv\*,__pycache__\*,dist\*"
[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\start.bat"; WorkingDir: "{app}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\start.bat"; WorkingDir: "{app}"
[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\install.ps1"""; Flags: runhidden waituntilterminated
