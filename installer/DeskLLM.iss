; DeskLLM installer. Built by build.ps1; AppBuild points at the PyInstaller output folder.
#define AppVersion "0.9.1"
#ifndef AppBuild
  #define AppBuild "C:\dlb\dist\DeskLLM"
#endif

[Setup]
AppId={{7C3E1B52-4D0A-4E6F-9A51-2F8B6D3C9E10}
AppName=DeskLLM
AppVersion={#AppVersion}
AppVerName=DeskLLM {#AppVersion} Beta
AppPublisher=DeskLLM
DefaultDirName={autopf}\DeskLLM
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
ArchiveExtraction=full
Compression=lzma2/max
SolidCompression=yes
OutputDir=output
OutputBaseFilename=DeskLLM-Setup-{#AppVersion}
SetupIconFile=..\assets\deskllm.ico
UninstallDisplayIcon={app}\DeskLLM.exe
UninstallDisplayName=DeskLLM
CloseApplications=yes
; DeskLLM holds this mutex while it runs: setup and uninstall ask to close it instead of leaving locked files behind
AppMutex=DeskLLM.Running
WizardStyle=modern dark hidebevels
WizardBackColor=#1e1e1e
WizardImageFile=wizard_large.png
WizardSmallImageFile=wizard_small.png
WizardImageBackColor=#171717
WizardImageStretch=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[CustomMessages]
english.TypeCustom=Your selection
turkish.TypeCustom=Senin seçimin
english.CompApp=DeskLLM (required: app, Python and AI engine)
turkish.CompApp=DeskLLM (zorunlu: uygulama, Python ve yapay zekâ motoru)
english.CompCuda=NVIDIA CUDA engine, faster on RTX 30, 40 and 50 cards (620 MB download)
turkish.CompCuda=NVIDIA CUDA motoru, RTX 30, 40 ve 50 kartlarda daha hızlı (620 MB indirir)
english.CuDAInstalling=Setting up the CUDA engine, this can take a few minutes...
turkish.CuDAInstalling=CUDA motoru hazırlanıyor, birkaç dakika sürebilir...
english.CompVoice=Speech recognition for the microphone, any language (Whisper)
turkish.CompVoice=Mikrofon için konuşma tanıma, her dilde (Whisper)
english.CompVoiceTurbo=Turbo: most accurate, best with a graphics card (547 MB download)
turkish.CompVoiceTurbo=Turbo: en doğru yazan, ekran kartıyla en iyisi (547 MB indirir)
english.CompVoiceSmall=Small: lighter, for computers without a graphics card (181 MB download)
turkish.CompVoiceSmall=Small: daha hafif, ekran kartı olmayan bilgisayarlar için (181 MB indirir)
english.CompDocs=Search documents by meaning (better answers from your files)
turkish.CompDocs=Belgelerde anlamına göre arama (dosyalarından daha iyi cevap)
english.CompModel=Starter AI model: Gemma 4 E4B (needs about 6 GB VRAM or plenty of RAM)
turkish.CompModel=Başlangıç yapay zekâ modeli: Gemma 4 E4B (yaklaşık 6 GB VRAM ya da bol RAM ister)
english.TaskDesktop=Create a desktop shortcut
turkish.TaskDesktop=Masaüstüne kısayol oluştur
english.DownloadTitle=Downloading optional items
turkish.DownloadTitle=İsteğe bağlı parçalar indiriliyor
english.DownloadDesc=Press Cancel to skip what is left. You can get these inside the app later.
turkish.DownloadDesc=Kalanları atlamak için İptal'e bas. Bunları sonra uygulamanın içinden de alabilirsin.
english.DownloadFailed=These optional items could not be installed:%n%n%1%n%nDeskLLM works without them. You can download them inside the app later.
turkish.DownloadFailed=Bu isteğe bağlı parçalar kurulamadı:%n%n%1%n%nDeskLLM onlar olmadan da çalışır. Sonra uygulamanın içinden indirebilirsin.
english.RemoveData=Also delete your chats and downloaded models?%n%nYes: the DeskLLM folder is removed completely. This cannot be undone.%n%nNo: your chats and models stay in this folder, and if you install DeskLLM there again you continue where you left off:%n%1
turkish.RemoveData=Sohbetlerin ve indirdiğin modeller de silinsin mi?%n%nEvet: DeskLLM klasörü tamamen silinir. Bu işlem geri alınamaz.%n%nHayır: sohbetlerin ve modellerin bu klasörde kalır, DeskLLM'i aynı yere yeniden kurarsan kaldığın yerden devam edersin:%n%1
english.RunApp=Open DeskLLM
turkish.RunApp=DeskLLM'i aç

[Types]
Name: "custom"; Description: "{cm:TypeCustom}"; Flags: iscustom

[Components]
Name: "app"; Description: "{cm:CompApp}"; Types: custom; Flags: fixed
Name: "cuda"; Description: "{cm:CompCuda}"; ExtraDiskSpaceRequired: 700000000; Check: HasNvidiaDriver
Name: "voice"; Description: "{cm:CompVoice}"
Name: "voice\turbo"; Description: "{cm:CompVoiceTurbo}"; ExtraDiskSpaceRequired: 574041195; Flags: exclusive
Name: "voice\small"; Description: "{cm:CompVoiceSmall}"; ExtraDiskSpaceRequired: 190085487; Flags: exclusive
Name: "docs"; Description: "{cm:CompDocs}"; ExtraDiskSpaceRequired: 333590944
Name: "model"; Description: "{cm:CompModel}"; ExtraDiskSpaceRequired: 5405170144

[Tasks]
Name: "desktopicon"; Description: "{cm:TaskDesktop}"

[InstallDelete]
; An update replaces the program files. chats and models stay.
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\engine_cuda"
; Speech packs of the old Vosk recognizer (before 0.9.1): the app uses Whisper now
Type: filesandordirs; Name: "{app}\models\vosk-tr"
Type: filesandordirs; Name: "{app}\models\vosk-en"

[UninstallDelete]
Type: filesandordirs; Name: "{app}\engine_cuda"

[Files]
Source: "{#AppBuild}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: app

[Icons]
Name: "{autoprograms}\DeskLLM"; Filename: "{app}\DeskLLM.exe"
Name: "{autodesktop}\DeskLLM"; Filename: "{app}\DeskLLM.exe"; Tasks: desktopicon

[Registry]
; Removes the "start with Windows" entry the app may have added
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "DeskLLM"; Flags: dontcreatekey uninsdeletevalue

[Run]
Filename: "{app}\DeskLLM.exe"; Description: "{cm:RunApp}"; Flags: nowait postinstall skipifsilent

[Code]
const
  WHISPER_URL = 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/';
  VOICE_TURBO = 'ggml-large-v3-turbo-q5_0.bin';
  VOICE_SMALL = 'ggml-small-q5_1.bin';
  EMBED_FILE = 'embeddinggemma-300M-Q8_0.gguf';
  EMBED_URL = 'https://huggingface.co/ggml-org/embeddinggemma-300M-GGUF/resolve/main/embeddinggemma-300M-Q8_0.gguf';
  MODEL_FILE = 'google_gemma-4-E4B-it-Q4_K_M.gguf';
  MODEL_URL = 'https://huggingface.co/bartowski/google_gemma-4-E4B-it-GGUF/resolve/main/google_gemma-4-E4B-it-Q4_K_M.gguf';
  { CUDA build of the same engine version; its math libraries come straight from NVIDIA }
  ENGINE_ZIP = 'deskllm-cuda-engine.zip';
  ENGINE_URL = 'https://github.com/abetlen/llama-cpp-python/releases/download/v0.3.36-cu130/llama_cpp_python-0.3.36-py3-none-win_amd64.whl';
  CUBLAS_ZIP = 'deskllm-cublas.zip';
  CUBLAS_ROOT = 'libcublas-windows-x86_64-13.1.0.3-archive';
  CUBLAS_URL = 'https://developer.download.nvidia.com/compute/cuda/redist/libcublas/windows-x86_64/libcublas-windows-x86_64-13.1.0.3-archive.zip';

var
  DownloadPage: TDownloadWizardPage;
  Failed: String;

function HasNvidiaDriver: Boolean;
begin
  Result := FileExists(ExpandConstant('{sys}\nvcuda.dll'));
end;

function ComponentsOnCommandLine: Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
    if (Pos('/COMPONENTS=', Uppercase(ParamStr(I))) = 1) or (Pos('/TYPE=', Uppercase(ParamStr(I))) = 1) then
      Result := True;
end;

procedure InitializeWizard;
begin
  DownloadPage := CreateDownloadPage(CustomMessage('DownloadTitle'), CustomMessage('DownloadDesc'), nil);
  DownloadPage.ShowBaseNameInsteadOfUrl := True;
  { Suggested parts only on a first install: an update keeps what the user chose last time,
    and a choice given on the command line is never overridden. }
  if (WizardForm.PrevAppDir <> '') or ComponentsOnCommandLine then
    Exit;
  if HasNvidiaDriver then
    WizardSelectComponents('cuda');
  WizardSelectComponents('voice\turbo');
end;

procedure AddFailed(const Name: String);
begin
  Failed := Failed + '- ' + Name + #13#10;
end;

{ Optional parts never stop the install: a failure is noted and reported at the end. }
function Fetch(const Component, Url, FileName, Sha256: String): Boolean;
begin
  Result := True;
  if not WizardIsComponentSelected(Component) or FileExists(ExpandConstant('{tmp}\' + FileName)) then
    Exit;
  DownloadPage.Clear;
  DownloadPage.Add(Url, FileName, Sha256);
  try
    DownloadPage.Download;
  except
    Log('Download failed: ' + FileName + ': ' + GetExceptionMessage);
    AddFailed(FileName);
    Result := not DownloadPage.AbortedByUser;
  end;
end;

procedure DownloadOptional;
begin
  Failed := '';
  DownloadPage.Show;
  try
    if Fetch('voice\turbo', WHISPER_URL + VOICE_TURBO, VOICE_TURBO, '394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2') then
      if Fetch('voice\small', WHISPER_URL + VOICE_SMALL, VOICE_SMALL, 'ae85e4a935d7a567bd102fe55afc16bb595bdb618e11b2fc7591bc08120411bb') then
        if Fetch('docs', EMBED_URL, EMBED_FILE, 'b5ce9d77a3fc4b3b39ccb5643c36777911cc4eb46a66962eadfa3f5f60490d63') then
          if Fetch('cuda', ENGINE_URL, ENGINE_ZIP, '2db1d93d452244cbb400d32c64c2467f2f2d373f8014a60b778b5b67973ed9db') then
            if Fetch('cuda', CUBLAS_URL, CUBLAS_ZIP, '4ac4847bbe4f7709b244956fcfc32197a2954ee70b155cb67eebd9ee26f7e339') then
              Fetch('model', MODEL_URL, MODEL_FILE, 'd35a3aa7a6d47de237fd488bb6f7f3efd62908d828f85a63da0ee93acdbefe9f');
  finally
    DownloadPage.Hide;
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = wpReady then
    DownloadOptional;
end;

procedure MoveDlls(const Source, Dest: String);
var
  Found: TFindRec;
begin
  if not FindFirst(Source + '\*.dll', Found) then
    RaiseException('no files in ' + Source);
  try
    repeat
      if not (RenameFile(Source + '\' + Found.Name, Dest + '\' + Found.Name)
          or CopyFile(Source + '\' + Found.Name, Dest + '\' + Found.Name, False)) then
        RaiseException('could not move ' + Found.Name);
    until not FindNext(Found);
  finally
    FindClose(Found);
  end;
end;

{ The app uses this folder when it is complete, so a failed step removes all of it. }
procedure InstallCuda;
var
  Engine, Blas, Unpack, Target: String;
begin
  Engine := ExpandConstant('{tmp}\' + ENGINE_ZIP);
  Blas := ExpandConstant('{tmp}\' + CUBLAS_ZIP);
  if not (FileExists(Engine) and FileExists(Blas)) then
    Exit;
  WizardForm.StatusLabel.Caption := CustomMessage('CuDAInstalling');
  Unpack := ExpandConstant('{tmp}\cuda_unpack');
  Target := ExpandConstant('{app}\engine_cuda');
  try
    ForceDirectories(Unpack);
    ForceDirectories(Target);
    ExtractArchive(Blas, Unpack, '', True, nil);
    ExtractArchive(Engine, Unpack, '', True, nil);
    MoveDlls(Unpack + '\' + CUBLAS_ROOT + '\bin\x64', Target);
    MoveDlls(Unpack + '\llama_cpp\lib', Target);
  except
    Log('CUDA install failed: ' + GetExceptionMessage);
    DelTree(Target, True, True, True);
    AddFailed('NVIDIA CUDA');
  end;
  DelTree(Unpack, True, True, True);
end;

function MoveDownloaded(const FileName, Dir: String): Boolean;
var
  Source, Dest: String;
begin
  Result := False;
  Source := ExpandConstant('{tmp}\' + FileName);
  if not FileExists(Source) then
    Exit;
  Dest := Dir + '\' + FileName;
  ForceDirectories(Dir);
  DeleteFile(Dest);
  Result := RenameFile(Source, Dest) or CopyFile(Source, Dest, False);
  if not Result then
    AddFailed(FileName);
end;

{ A first install starts in the setup language, with the starter model already selected. }
procedure WriteFirstConfig(const ModelReady: Boolean);
var
  Config, Path: String;
  Lines: TArrayOfString;
begin
  Config := ExpandConstant('{app}\chats\_config.json');
  if FileExists(Config) or not (ModelReady or (ActiveLanguage = 'turkish')) then
    Exit;
  Path := ExpandConstant('{app}\models\ai_models\') + MODEL_FILE;
  StringChangeEx(Path, '\', '\\', True);
  SetArrayLength(Lines, 1);
  Lines[0] := '{"auto_save_chats": true';
  if ActiveLanguage = 'turkish' then
    Lines[0] := Lines[0] + ', "language": "\ud83c\uddf9\ud83c\uddf7 T\u00fcrk\u00e7e"';
  if ModelReady then
    Lines[0] := Lines[0] + ', "backend": "GGUF / llama.cpp", "model": "' + MODEL_FILE + '", "loaded_models": ["' + Path + '"]';
  Lines[0] := Lines[0] + '}';
  ForceDirectories(ExpandConstant('{app}\chats'));
  SaveStringsToUTF8FileWithoutBOM(Config, Lines, False);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then begin
    InstallCuda;
    MoveDownloaded(VOICE_TURBO, ExpandConstant('{app}\models\whisper'));
    MoveDownloaded(VOICE_SMALL, ExpandConstant('{app}\models\whisper'));
    MoveDownloaded(EMBED_FILE, ExpandConstant('{app}\models\embedding'));
    WriteFirstConfig(MoveDownloaded(MODEL_FILE, ExpandConstant('{app}\models\ai_models')));
    if Failed <> '' then
      SuppressibleMsgBox(FmtMessage(CustomMessage('DownloadFailed'), [Failed]), mbInformation, MB_OK, IDOK);
  end;
end;

{ Only the folders DeskLLM itself writes are deleted, never the whole install folder:
  someone may have installed into a folder that holds other files too. }
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  App: String;
  I: Integer;
begin
  if (CurUninstallStep = usPostUninstall) and not UninstallSilent then begin
    App := ExpandConstant('{app}');
    if MsgBox(FmtMessage(CustomMessage('RemoveData'), [App]), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      { An antivirus scan can hold a file for a moment, so a failed attempt is tried again }
      for I := 1 to 10 do begin
        DelTree(App + '\chats', True, True, True);
        DelTree(App + '\models', True, True, True);
        DelTree(App + '\engine_cuda', True, True, True);
        if RemoveDir(App) or not DirExists(App) then
          Break;
        Sleep(300);
      end;
  end;
end;
