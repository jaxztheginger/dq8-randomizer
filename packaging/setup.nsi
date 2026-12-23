Unicode true
SetCompressor /SOLID lzma
!include MUI2.nsh
!define NAME "DQ8 Randomizer"
!define TITLE "Dragon Quest VIII Randomizer"
!define PARTS "randomizer_files"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\DQ8Randomizer"
Name "${TITLE}"
OutFile "${OUT}"
RequestExecutionLevel user
InstallDir "$PROFILE\${NAME}"
InstallDirRegKey HKCU "Software\DQ8Randomizer" "Folder"
ManifestDPIAware true
BrandingText " "
!define MUI_ICON "${ICON}"
!define MUI_UNICON "${ICON}"
!define MUI_WELCOMEFINISHPAGE_BITMAP "${SIDE}"
!define MUI_ABORTWARNING
!define MUI_DIRECTORYPAGE_TEXT_TOP "Everything goes into one folder, including the randomized games you make. Each game needs about 4.5 GB, so pick a drive with room."
!define MUI_FINISHPAGE_RUN "$INSTDIR\${NAME}.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Open the randomizer"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!define MUI_UNCONFIRMPAGE_TEXT_TOP "The randomizer will be removed. Your randomized games and spoiler lists are kept."
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

!macro CLOSED un
Function ${un}.onInit
  again:
  FindWindow $0 "" "${TITLE}"
  StrCmp $0 0 ok
  MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Please close the randomizer first." /SD IDCANCEL IDRETRY again
  Abort
  ok:
FunctionEnd
!macroend
!insertmacro CLOSED ""
!insertmacro CLOSED "un"

Section
  SetOutPath "$INSTDIR"
  RMDir /r "$INSTDIR\${PARTS}"
  File /r "${APP}\*"
  CreateDirectory "$INSTDIR\Randomized Games"
  CreateDirectory "$INSTDIR\Spoiler Lists"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortCut "$SMPROGRAMS\${TITLE}.lnk" "$INSTDIR\${NAME}.exe"
  CreateShortCut "$DESKTOP\${TITLE}.lnk" "$INSTDIR\${NAME}.exe"
  WriteRegStr HKCU "Software\DQ8Randomizer" "Folder" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "DisplayName" "${TITLE}"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\${NAME}.exe"
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${KEY}" "NoRepair" 1
SectionEnd

Section Uninstall
  ; only what was installed: games and spoiler lists stay
  RMDir /r "$INSTDIR\${PARTS}"
  Delete "$INSTDIR\${NAME}.exe"
  Delete "$INSTDIR\README.txt"
  Delete "$INSTDIR\settings.json"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR\Randomized Games"
  RMDir "$INSTDIR\Spoiler Lists"
  SetOutPath "$TEMP"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\${TITLE}.lnk"
  Delete "$DESKTOP\${TITLE}.lnk"
  DeleteRegKey HKCU "${KEY}"
  DeleteRegKey HKCU "Software\DQ8Randomizer"
SectionEnd
