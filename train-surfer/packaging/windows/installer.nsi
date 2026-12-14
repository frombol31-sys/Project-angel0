; Установщик «Зацепер» для Windows 10/11 (без прав администратора)
Unicode true
!include "MUI2.nsh"
Name "Зацепер"
OutFile "${OUTDIR}\Zaceper-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\Zaceper"
InstallDirRegKey HKCU "Software\Zaceper" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
BrandingText "Зацепер 1.0"
VIProductVersion "1.0.0.0"
VIAddVersionKey "ProductName" "Зацепер"
VIAddVersionKey "FileDescription" "Установка игры «Зацепер»"
VIAddVersionKey "FileVersion" "1.0"

!define MUI_ICON "..\icon\zaceper.ico"
!define MUI_UNICON "..\icon\zaceper.ico"
!define MUI_WELCOMEPAGE_TITLE "Установка «Зацепер»"
!define MUI_WELCOMEPAGE_TEXT "Симулятор зацепера на поездах.$\r$\n$\r$\nЭто игра. На настоящей железной дороге за такое платят жизнью.$\r$\n$\r$\nНажми «Далее», чтобы продолжить."
!define MUI_FINISHPAGE_RUN "$INSTDIR\Zaceper.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Запустить «Зацепер»"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Russian"

Section "Игра"
  SetOutPath "$INSTDIR"
  File "${OUTDIR}\Zaceper.exe"
  File "..\icon\zaceper.ico"
  SetOutPath "$INSTDIR\game"
  File "..\..\dist\index.html"
  SetOutPath "$INSTDIR"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortCut "$DESKTOP\Зацепер.lnk" "$INSTDIR\Zaceper.exe" "" "$INSTDIR\zaceper.ico"
  CreateDirectory "$SMPROGRAMS\Зацепер"
  CreateShortCut "$SMPROGRAMS\Зацепер\Зацепер.lnk" "$INSTDIR\Zaceper.exe" "" "$INSTDIR\zaceper.ico"
  CreateShortCut "$SMPROGRAMS\Зацепер\Удалить.lnk" "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\Zaceper" "InstallDir" "$INSTDIR"
  !define UK "Software\Microsoft\Windows\CurrentVersion\Uninstall\Zaceper"
  WriteRegStr HKCU "${UK}" "DisplayName" "Зацепер"
  WriteRegStr HKCU "${UK}" "DisplayVersion" "1.0"
  WriteRegStr HKCU "${UK}" "Publisher" "Зацепер"
  WriteRegStr HKCU "${UK}" "DisplayIcon" "$INSTDIR\zaceper.ico"
  WriteRegStr HKCU "${UK}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UK}" "NoModify" 1
  WriteRegDWORD HKCU "${UK}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\Зацепер.lnk"
  RMDir /r "$SMPROGRAMS\Зацепер"
  RMDir /r "$INSTDIR\game"
  Delete "$INSTDIR\Zaceper.exe"
  Delete "$INSTDIR\zaceper.ico"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Zaceper"
  DeleteRegKey HKCU "Software\Zaceper"
SectionEnd
