; سكريبت برنامج التثبيت (Inno Setup 6) - بيطلّع TurboDownloader-Setup.exe
#define AppName "Turbo Downloader"
#define AppVersion "1.0.0"
#define AppExe "TurboDownloader.exe"

[Setup]
AppId={{8F3A1C2E-5B7D-4E9A-9C1F-2D6E8B4A7C10}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Turbo Downloader
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
UninstallDisplayIcon={app}\{#AppExe}
SetupIconFile=icon.ico
OutputDir=installer_output
OutputBaseFilename=TurboDownloader-Setup
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequiredOverridesAllowed=dialog
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"
Name: "startup"; Description: "Start Turbo Downloader with Windows (in the tray)"; GroupDescription: "Options:"; Flags: unchecked

[Files]
Source: "dist\TurboDownloader\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "browser_extension\*"; DestDir: "{app}\browser_extension"; Flags: ignoreversion recursesubdirs
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{group}\Browser extension folder"; Filename: "{app}\browser_extension"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExe}"; Parameters: "--minimized"; Tasks: startup

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent
