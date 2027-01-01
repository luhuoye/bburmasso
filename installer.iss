[Setup]
AppId=bburmasso
AppName=bburmasso
AppVersion=1.0.1
AppPublisher=泸沽实验三班
DefaultDirName={localappdata}\Programs\bburmasso
DisableDirPage=no
DisableWelcomePage=yes
DisableReadyPage=yes
DisableFinishedPage=yes
DisableProgramGroupPage=yes
OutputDir=release
OutputBaseFilename=bburmasso-1.0.1-Setup
Compression=lzma2
SolidCompression=yes
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\bburmasso.exe
PrivilegesRequired=lowest
[Languages]
Name: "chinesesimp"; MessagesFile: "ChineseSimplified.isl"
[Files]
Source: "dist\bburmasso\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Dirs]
Name: "{app}\png"
[Icons]
Name: "{autodesktop}\bburmasso"; Filename: "{app}\bburmasso.exe"; WorkingDir: "{app}"
Name: "{autoprograms}\bburmasso"; Filename: "{app}\bburmasso.exe"; WorkingDir: "{app}"
