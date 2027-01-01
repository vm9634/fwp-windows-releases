; FWP ERPNext for Windows — Complete Self-Contained Installer (v0.6.9)
; Features:
; - Customizable Program, Database & Data, Backups, Logs, Start Menu folders (defaults pre-filled)
; - Customizable App Port at install time (default 8000, changeable anytime in Settings)
; - Desktop Shortcut (checked by default)
; - Silent conditional Microsoft VC++ 2015-2022 (x64) runtime pre-check
; - Zero Docker, zero WSL, zero Linux VM, zero secrets/personal data included.

#define MyAppName "ERPNext for Windows"
#define MyAppVersion "0.6.9"
#define MyAppPublisher "FWP"
#define MyAppExeName "FWP-Control-Center.exe"

[Setup]
AppId={{8F3B4D1E-52C6-4A9E-9A1D-2B7C8E3F4A51}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
SetupIconFile=erpnext.ico
DefaultDirName={localappdata}\Programs\FWP-ERPNext
DefaultGroupName={#MyAppName}
DisableDirPage=no
DisableProgramGroupPage=no
OutputDir=dist
OutputBaseFilename=FWP-ERPNext-Setup-{#MyAppVersion}
Compression=lzma2/fast
SolidCompression=no
DiskSpanning=no
WizardStyle=modern
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}
CloseApplications=yes
CloseApplicationsFilter=*.exe,*.dll
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce
Name: "bootservice"; Description: "Start ERPNext automatically on PC restart (runs without user login)"; GroupDescription: "Startup:"; Flags: checkedonce
Name: "autostart"; Description: "Show ERPNext tray icon at Windows login (Administrators group only)"; GroupDescription: "Startup:"; Flags: checkedonce

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "FWP-ERPNext"; ValueData: """{app}\{#MyAppExeName}"" --tray"; Flags: uninsdeletevalue; Tasks: autostart

[Files]
Source: "stage\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\assets-manifest\erpnext.ico"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; IconFilename: "{app}\assets-manifest\erpnext.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\runtime\vcredist\vc_redist.x64.exe"; Parameters: "/install /quiet /norestart"; StatusMsg: "Checking system runtime components..."; Flags: waituntilterminated skipifdoesntexist; Check: NeedsVCRedist
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent

[Code]
var
  PathsPage: TInputDirWizardPage;
  PortPage: TInputQueryWizardPage;

function NeedsVCRedist: Boolean;
var
  Installed: Cardinal;
begin
  Result := True;
  if RegQueryDWordValue(HKLM, 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64', 'Installed', Installed) then
  begin
    if Installed = 1 then
      Result := False;
  end;
end;

procedure InitializeWizard;
begin
  PathsPage := CreateInputDirPage(
    wpSelectDir,
    'Choose Data, Backup & Logs Folders',
    'Customize storage locations (defaults are already filled in).',
    'Keep the default paths or click Browse to place your database, backups, or logs on another drive (for example D:\ or E:\).'#13#10'Your data and backups are always preserved during upgrades and uninstalls.',
    False,
    'FWP-ERPNext-Data'
  );
  PathsPage.Add('Database & Company Data Folder (default recommended):');
  PathsPage.Add('Backups Folder (can be a separate drive / external disk):');
  PathsPage.Add('Logs Folder:');
  PathsPage.Values[0] := ExpandConstant('{localappdata}\FWP-ERPNext-Data');
  PathsPage.Values[1] := ExpandConstant('{localappdata}\FWP-ERPNext-Data\backups');
  PathsPage.Values[2] := ExpandConstant('{localappdata}\FWP-ERPNext-Data\logs');

  PortPage := CreateInputQueryPage(
    PathsPage.ID,
    'Choose ERPNext Port Number',
    'Select the port number ERPNext will run on (can be changed later in Settings).',
    'Default port is 8000 (example: http://127.0.0.1:8000). Enter any free port between 1024 and 65535.'
  );
  PortPage.Add('ERPNext App Port:', False);
  PortPage.Values[0] := '8000';
end;

function NextButtonClick(CurPageID: Integer): Boolean;
var
  PortNum: Integer;
begin
  Result := True;
  if CurPageID = PortPage.ID then
  begin
    PortNum := StrToIntDef(Trim(PortPage.Values[0]), -1);
    if (PortNum < 1024) or (PortNum > 65535) then
    begin
      MsgBox('Please enter a valid port number between 1024 and 65535 (for example 8000).', mbError, MB_OK);
      Result := False;
    end;
  end;
end;

function PsEscape(S: string): string;
begin
  Result := S;
  StringChangeEx(Result, '''', '''''', True);
end;

procedure StopExistingFwpProcesses(AppDir: string);
var
  ResultCode: Integer;
  PsCmd: string;
begin
  if (AppDir = '') or (not DirExists(AppDir)) then Exit;
  // Stop only our boot service task and processes running strictly from AppDir (never touches unrelated apps or services)
  PsCmd :=
    '-NoProfile -ExecutionPolicy Bypass -Command "' +
    'schtasks /End /TN ''FWP-ERPNext-Server'' 2>$null | Out-Null; ' +
    '$pfx = ''' + PsEscape(AppDir) + '\''; $pfx = $pfx.ToLower(); ' +
    '$procs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.ExecutablePath -and $_.ExecutablePath.ToLower().StartsWith($pfx) }; ' +
    'foreach ($p in $procs) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }; ' +
    'Start-Sleep -Milliseconds 800"';
  Exec('powershell.exe', PsCmd, '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopExistingFwpProcesses(ExpandConstant('{app}'));
  Result := '';
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  DataDir, BackupsDir, LogsDir, SettingsFile, SettingsJson, PsReg: string;
  PortNum, ResultCode: Integer;
begin
  if CurStep = ssPostInstall then
  begin
    DataDir := Trim(PathsPage.Values[0]);
    BackupsDir := Trim(PathsPage.Values[1]);
    LogsDir := Trim(PathsPage.Values[2]);
    PortNum := StrToIntDef(Trim(PortPage.Values[0]), 8000);
    if DataDir <> '' then
    begin
      ForceDirectories(DataDir);
      SaveStringToFile(ExpandConstant('{app}\data_root.txt'), DataDir, False);
      // Seed initial app_port only when settings file does not yet exist (preserves upgrades!)
      SettingsFile := DataDir + '\data\fwp_settings.json';
      if not FileExists(SettingsFile) then
      begin
        ForceDirectories(DataDir + '\data');
        SettingsJson :=
          '{'#13#10 +
          '  "db_mode": "builtin",'#13#10 +
          '  "db_host": "127.0.0.1",'#13#10 +
          '  "db_port": 3306,'#13#10 +
          '  "db_name": "fwp_erpnext",'#13#10 +
          '  "db_user": "root",'#13#10 +
          '  "db_password": "",'#13#10 +
          '  "network_mode": "local",'#13#10 +
          '  "app_port": ' + IntToStr(PortNum) + ','#13#10 +
          '  "public_url": ""'#13#10 +
          '}';
        SaveStringToFile(SettingsFile, SettingsJson, False);
      end;
    end;
    if BackupsDir <> '' then
    begin
      ForceDirectories(BackupsDir);
      SaveStringToFile(ExpandConstant('{app}\backups_root.txt'), BackupsDir, False);
    end;
    if LogsDir <> '' then
    begin
      ForceDirectories(LogsDir);
      SaveStringToFile(ExpandConstant('{app}\logs_root.txt'), LogsDir, False);
    end;
    // Register pre-login boot-time background service task (FWP-022) when checked.
    // Omit --port so site_runner.py always reads the latest user-configured port from fwp_settings.json!
    if WizardIsTaskSelected('bootservice') then
    begin
      PsReg :=
        '-NoProfile -ExecutionPolicy Bypass -Command "' +
        '$q = [char]34; ' +
        '$a = New-ScheduledTaskAction -Execute ''' + PsEscape(ExpandConstant('{app}\runtime\python\python.exe')) + ''' -Argument (''-u '' + $q + ''' + PsEscape(ExpandConstant('{app}\src\fwp\site_runner.py')) + ''' + $q + '' --serve'') -WorkingDirectory ''' + PsEscape(ExpandConstant('{app}')) + '''; ' +
        '$t = New-ScheduledTaskTrigger -AtStartup; ' +
        '$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) -StartWhenAvailable; ' +
        '$p = New-ScheduledTaskPrincipal -UserId ''SYSTEM'' -LogonType ServiceAccount -RunLevel Highest; ' +
        'Register-ScheduledTask -TaskName ''FWP-ERPNext-Server'' -Action $a -Trigger $t -Settings $s -Principal $p -Force | Out-Null';
      if (DataDir <> '') and FileExists(DataDir + '\sites\fwp.localhost\site_config.json') then
        PsReg := PsReg + '; Start-ScheduledTask -TaskName ''FWP-ERPNext-Server'' -ErrorAction SilentlyContinue';
      PsReg := PsReg + '"';
      Exec('powershell.exe', PsReg, '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  ResultCode: Integer;
begin
  if CurUninstallStep = usUninstall then
  begin
    StopExistingFwpProcesses(ExpandConstant('{app}'));
    Exec('schtasks.exe', '/Delete /TN "FWP-ERPNext-Server" /F', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  end;
end;
