; ClipNest Windows installer. Build on Windows with Inno Setup 6.
;   iscc packaging\windows\clipnest.iss

#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\.build\frozen\clipnest"
#endif

[Setup]
AppId={{B7E4C1A2-6F38-4D91-9A20-4C8E5D2F7A11}
AppName=ClipNest
AppVersion={#AppVersion}
AppPublisher=ClipNest
DefaultDirName={autopf}\ClipNest
DefaultGroupName=ClipNest
DisableProgramGroupPage=yes
LicenseFile=..\common\terms_en.txt
InfoBeforeFile=info-before.txt
OutputDir=dist
OutputBaseFilename=ClipNest-Setup
SetupIconFile=assets\clipnest.ico
UninstallDisplayIcon={app}\clipnest.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DisableWelcomePage=no
ShowLanguageDialog=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked
Name: "startup"; Description: "Start ClipNest when I sign in"; GroupDescription: "Startup:"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\ClipNest"; Filename: "{app}\clipnest.exe"; Comment: "Local clipboard history"
Name: "{autodesktop}\ClipNest"; Filename: "{app}\clipnest.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "ClipNest"; ValueData: """{app}\clipnest.exe"""; Flags: uninsdeletevalue; Tasks: startup

[Run]
Filename: "{app}\clipnest.exe"; Description: "Launch ClipNest"; Flags: nowait postinstall skipifsilent
