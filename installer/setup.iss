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
WelcomeLabel2=Dastur alohida oynada ishlaydi. Internetga ulaning va taxminan 12 GB joy tayyorlang.%n%nPython 3.12 paketga kiritilgan. O'rnatgich WebView2, FFmpeg, Git, Deno, Ollama va kerakli AI modellarini tekshiradi. Yetishmayotgan qismlar yuklanadi. Bu biroz vaqt olishi mumkin.
ButtonNext=Keyingi >
ButtonInstall=O'rnatish
ButtonFinish=Tugatish

[Files]
Source: "bundle\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs
Source: "post-install.ps1"; DestDir: "{app}"; Flags: ignoreversion

Source: "setup-progress.ps1"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\FragForge"; Filename: "{app}\FragForge.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\FragForge"; Filename: "{app}\FragForge.exe"; WorkingDir: "{app}"

[Run]
Filename: "{app}\FragForge.exe"; Description: "FragForge dasturini ochish"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\.venv"
Type: files; Name: "{app}\desktop.log"
Type: files; Name: "{app}\setup.log"
Type: files; Name: "{app}\setup-error.txt"

[Code]
procedure ShowProgress(const S: String; const Error, FirstLine: Boolean);
var
  Fields: TStringList;
  Percent: Integer;
begin
  if Error or (Pos('FFPROGRESS' + #9, S) <> 1) then Exit;
  Fields := TStringList.Create;
  try
    Fields.StrictDelimiter := True;
    Fields.Delimiter := #9;
    Fields.DelimitedText := S;
    if Fields.Count <> 4 then Exit;
    Percent := StrToIntDef(Fields[1], -1);
    WizardForm.StatusLabel.Caption := Fields[2];
    WizardForm.FilenameLabel.Caption := Fields[3];
    if (Percent >= 0) and (Percent <= 100) then begin
      WizardForm.ProgressGauge.Style := npbstNormal;
      WizardForm.ProgressGauge.Max := 100;
      WizardForm.ProgressGauge.Position := Percent;
    end else
      WizardForm.ProgressGauge.Style := npbstMarquee;
  finally
    Fields.Free;
  end;
end;

procedure CurInstallProgressChanged(CurProgress, MaxProgress: Integer);
begin
  if MaxProgress > 0 then
    WizardForm.StatusLabel.Caption := Format('Dastur fayllari yozilmoqda   %d%%', [Round(100.0 * CurProgress / MaxProgress)]);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Code: Integer;
  Journal: String;
  Details: TArrayOfString;
  Reason: String;
begin
  if CurStep = ssPostInstall then begin
    WizardForm.StatusLabel.Caption := 'Paketlar va AI modellari yuklanmoqda. Oynani yopmang.';
    Journal := ExpandConstant('{app}\setup.log');
    WizardForm.FilenameLabel.Caption := Journal;
    WizardForm.ProgressGauge.Style := npbstMarquee;
    if not ExecAndLogOutput(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
      ExpandConstant('-NoProfile -NonInteractive -ExecutionPolicy Bypass -File "{app}\setup-progress.ps1"'),
      ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, Code, @ShowProgress) then
      RaiseException('PowerShell ishga tushmadi.');
    if (Code = 0) or (Code = 2) then begin
      WizardForm.ProgressGauge.Style := npbstNormal;
      WizardForm.ProgressGauge.Max := 100;
      WizardForm.ProgressGauge.Position := 100;
    end;
    if Code = 2 then
      SuppressibleMsgBox('Ayrim AI modellari yoki qo''shimcha vositalar tayyor emas. Qayta urinish uchun o''rnatgichni oching.' + #13#10 + Journal, mbInformation, MB_OK, IDOK)
    else if Code <> 0 then begin
      Reason := 'Komponentni sozlashda xato.';
      if LoadStringsFromFile(ExpandConstant('{app}\setup-error.txt'), Details) then
        if GetArrayLength(Details) > 0 then Reason := Details[0];
      RaiseException(Reason + #13#10 + Journal);
    end;
  end;
end;
