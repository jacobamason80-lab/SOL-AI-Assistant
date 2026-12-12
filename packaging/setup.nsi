Unicode true
Target amd64-unicode
Name "SOL 1.0.0 RC1"
OutFile "../dist/SOL-1.0.0-rc1-win-x64.exe"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\SOL"
SetCompressor /SOLID lzma
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\SOL-Assistant"
Page instfiles
UninstPage uninstConfirm
UninstPage instfiles
Section
  SetShellVarContext current
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\SOL"
  SetOutPath "$INSTDIR"
  File /r "../build/windows/payload/*"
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
  !include "../build/windows/remove.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
