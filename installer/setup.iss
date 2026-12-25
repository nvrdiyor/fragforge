[Setup]
AppId=FragForge.Desktop
AppName=FragForge
AppVersion={#Version}
DefaultDirName={localappdata}\Programs\FragForge
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableWelcomePage=no
WizardStyle=modern
UninstallDisplayIcon={app}\FragForge.exe
SetupIconFile=..\assets\icon\fragforge.ico
Compression=lzma
SolidCompression=yes
OutputDir=dist
OutputBaseFilename=FragForge-Setup
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
AppMutex=Local\FragForgeDesktop
DiskSpanning=no
ExtraDiskSpaceRequired=10000000000

[Messages]
WelcomeLabel1=FragForge {#Version}
WelcomeLabel2=Dastur alohida oynada ishlaydi. Internetga ulaning va taxminan 12 GB joy tayyorlang.%n%nO'rnatgich Python 3.12, WebView2, FFmpeg, Git, Deno, Ollama va kerakli AI modellarini tekshiradi. Yetishmayotgan qismlar yuklanadi. Bu biroz vaqt olishi mumkin.
ButtonNext=Keyingi >
ButtonInstall=O'rnatish
ButtonFinish=Tugatish

[Files]
Source: "bundle\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs
Source: "post-install.ps1"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\FragForge"; Filename: "{app}\FragForge.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\FragForge"; Filename: "{app}\FragForge.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\FragForge.exe"; Description: "FragForge dasturini ochish"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\.venv"
Type: files; Name: "{app}\desktop.log"
Type: files; Name: "{app}\setup.log"

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  Code: Integer;
  Journal: String;
begin
  if CurStep = ssPostInstall then begin
    WizardForm.StatusLabel.Caption := 'Paketlar va AI modellari yuklanmoqda. Oynani yopmang.';
    Journal := ExpandConstant('{app}\setup.log');
    WizardForm.FilenameLabel.Caption := Journal;
    if not Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
      ExpandConstant('-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "{app}\post-install.ps1"'),
      ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Code) then
      RaiseException('PowerShell ishga tushmadi.');
    if Code = 2 then
      SuppressibleMsgBox('Ayrim AI modellari yoki qo''shimcha vositalar tayyor emas. Qayta urinish uchun o''rnatgichni oching.' + #13#10 + Journal, mbInformation, MB_OK, IDOK)
    else if Code <> 0 then
      RaiseException('O''rnatishda xato. Internetni tekshiring va qayta urinib ko''ring.' + #13#10 + Journal);
  end;
end;
