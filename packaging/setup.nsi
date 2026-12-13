Unicode true
SetCompressor /SOLID lzma
!include "x64.nsh"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\SOL-Assistant"
; Inspect the existing interpreter without writing to it. Windows refuses
; exclusive write access while that image is running.
!macro CheckProgram
  IfFileExists "$INSTDIR\python.exe" 0 unlocked
  System::Call 'kernel32::CreateFileW(w "$INSTDIR\python.exe", i 0x40000000, i 0, p 0, i 3, i 0, p 0) p.r0'
  ${If} $0 == -1
    MessageBox MB_ICONSTOP "Close SOL and check folder permissions before continuing." /SD IDOK
    SetErrorLevel 32
    Abort
  ${EndIf}
  System::Call 'kernel32::CloseHandle(p r0)'
  unlocked:
!macroend

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "SOL requires 64-bit Windows." /SD IDOK
    Abort
  ${EndIf}
  SetShellVarContext current
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\SOL"
  IfFileExists "$INSTDIR\*.*" existing 0
  IfFileExists "$SMPROGRAMS\SOL Assistant.lnk" conflict ready
  existing:
  ReadRegStr $1 HKCU "${KEY}" "InstallLocation"
  StrCmp $1 $INSTDIR 0 conflict
  IfFileExists "$INSTDIR\manifest.json" 0 conflict
  IfFileExists "$INSTDIR\sol.py" ready conflict
  conflict:
    MessageBox MB_ICONSTOP "The SOL folder or Start shortcut belongs to an unrecognized installation. Setup has made no changes." /SD IDOK
    SetErrorLevel 80
    Abort
  ready:
  !insertmacro CheckProgram
FunctionEnd

Function un.onInit
  SetShellVarContext current
  ${If} $INSTDIR != "$LOCALAPPDATA\Programs\SOL"
    SetErrorLevel 80
    Abort
  ${EndIf}
  !insertmacro CheckProgram
FunctionEnd

Name "SOL 1.0.0 RC1"
OutFile "..\dist\SOL-1.0.0-rc1-win-x64.exe"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\SOL"
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles
Section
  SetShellVarContext current
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\SOL"
  SetOutPath "$INSTDIR"
  File /r "..\build\windows\payload\*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\SOL Assistant.lnk" "$INSTDIR\python.exe" '-B "$INSTDIR\sol.py"'
  WriteRegStr HKCU "${KEY}" "DisplayName" "SOL Assistant"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "1.0.0-rc1"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
SectionEnd
Section "Uninstall"
  SetShellVarContext current
  Delete "$SMPROGRAMS\SOL Assistant.lnk"
  DeleteRegKey HKCU "${KEY}"
  !include "..\build\windows\remove.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
