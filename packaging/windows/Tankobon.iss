[Setup]
AppId=Tankobon.Desktop.Reader
AppName=Void.cbz
AppVersion=1.0.0
DefaultDirName={localappdata}\Programs\Void.cbz
DefaultGroupName=Void.cbz
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\..\release
OutputBaseFilename=Void.cbz_Setup_1.0.0_x64
SetupIconFile=..\..\assets\tankobon.ico
UninstallDisplayIcon={app}\Void.cbz.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes
[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked
Name: cbzassoc; Description: "Register Void.cbz as an Open with option for CBZ files"; Flags: unchecked
[Files]
Source: "..\..\dist\Void.cbz\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Void.cbz"; Filename: "{app}\Void.cbz.exe"
Name: "{userdesktop}\Void.cbz"; Filename: "{app}\Void.cbz.exe"; Tasks: desktopicon
[Registry]
Root: HKCU; Subkey: "Software\Classes\VoidCBZ.Archive"; ValueType: string; ValueData: "Void.cbz manga archive"; Flags: uninsdeletekey; Tasks: cbzassoc
Root: HKCU; Subkey: "Software\Classes\VoidCBZ.Archive\DefaultIcon"; ValueType: string; ValueData: "{app}\Void.cbz.exe,0"; Tasks: cbzassoc
Root: HKCU; Subkey: "Software\Classes\VoidCBZ.Archive\shell\open\command"; ValueType: string; ValueData: """{app}\Void.cbz.exe"" ""%1"""; Tasks: cbzassoc
Root: HKCU; Subkey: "Software\Classes\.cbz\OpenWithProgids"; ValueType: string; ValueName: "VoidCBZ.Archive"; ValueData: ""; Flags: uninsdeletevalue; Tasks: cbzassoc
[Run]
Filename: "{app}\Void.cbz.exe"; Description: "Launch Void.cbz"; Flags: nowait postinstall skipifsilent
