[Setup]
AppId=bburmasso
AppName=bburmasso
AppVersion=1.0.0
AppPublisher=泸沽实验三班
DefaultDirName={autopf}\bburmasso
DisableDirPage=no
OutputDir=release
OutputBaseFilename=bburmasso-1.0.0-Setup
Compression=lzma2
SolidCompression=yes
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\bburmasso.exe
PrivilegesRequired=admin
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
[Files]
Source: "dist\bburmasso\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{autoprograms}\bburmasso"; Filename: "{app}\bburmasso.exe"
