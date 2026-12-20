; Установщик «AI PROTOCOL — Трилогия · Definitive Edition» для Windows 10/11 (64 бит, без прав администратора).
; Одно приложение: меню трилогии и все три игры, браузер и интернет не нужны.
Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
Name "AI PROTOCOL — Трилогия"
OutFile "${OUTDIR}\AIProtocol-Trilogy-DE-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\AIProtocolTrilogy"
InstallDirRegKey HKCU "Software\AIProtocolTrilogy" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
BrandingText "AI PROTOCOL — Трилогия · Definitive Edition ${VER}"
VIProductVersion "${VER}.0"
VIAddVersionKey "ProductName" "AI PROTOCOL — Трилогия"
VIAddVersionKey "FileDescription" "Установка «AI PROTOCOL — Трилогия · Definitive Edition»"
VIAddVersionKey "FileVersion" "${VER}"
VIAddVersionKey "ProductVersion" "${VER}"

!define MUI_ICON "..\icon\trilogy.ico"
!define MUI_UNICON "..\icon\trilogy.ico"
!define MUI_WELCOMEPAGE_TITLE "AI PROTOCOL — Трилогия$\r$\nDefinitive Edition ${VER}"
!define MUI_WELCOMEPAGE_TEXT "Три игры одной линии:$\r$\n$\r$\nI. Зацепер (2014–2015)$\r$\nII. Конечная (2040–2041)$\r$\nIII. Gore Zone (2041)$\r$\n$\r$\nСледующая часть открывается, когда пройдена предыдущая. Браузер и интернет не нужны.$\r$\n$\r$\nНажми «Далее», чтобы продолжить."
!define MUI_FINISHPAGE_RUN "$INSTDIR\AIProtocolTrilogy.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Запустить трилогию"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Russian"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "Трилогия работает только на 64-битной Windows 10/11."
    Abort
  ${EndIf}
FunctionEnd

Section "Игры"
  nsExec::Exec 'taskkill /IM AIProtocolTrilogy.exe /F'
  RMDir /r "$INSTDIR\resources"
  RMDir /r "$INSTDIR\locales"
  SetOutPath "$INSTDIR"
  File /r "${STAGE}\*.*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortCut "$DESKTOP\AI PROTOCOL Трилогия.lnk" "$INSTDIR\AIProtocolTrilogy.exe" "" "$INSTDIR\trilogy.ico"
  CreateDirectory "$SMPROGRAMS\AI PROTOCOL Трилогия"
  CreateShortCut "$SMPROGRAMS\AI PROTOCOL Трилогия\AI PROTOCOL Трилогия.lnk" "$INSTDIR\AIProtocolTrilogy.exe" "" "$INSTDIR\trilogy.ico"
  CreateShortCut "$SMPROGRAMS\AI PROTOCOL Трилогия\Удалить.lnk" "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\AIProtocolTrilogy" "InstallDir" "$INSTDIR"
  !define UK "Software\Microsoft\Windows\CurrentVersion\Uninstall\AIProtocolTrilogy"
  WriteRegStr HKCU "${UK}" "DisplayName" "AI PROTOCOL — Трилогия · Definitive Edition"
  WriteRegStr HKCU "${UK}" "DisplayVersion" "${VER}"
  WriteRegStr HKCU "${UK}" "Publisher" "AI PROTOCOL"
  WriteRegStr HKCU "${UK}" "DisplayIcon" "$INSTDIR\AIProtocolTrilogy.exe"
  WriteRegStr HKCU "${UK}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UK}" "NoModify" 1
  WriteRegDWORD HKCU "${UK}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  nsExec::Exec 'taskkill /IM AIProtocolTrilogy.exe /F'
  Delete "$DESKTOP\AI PROTOCOL Трилогия.lnk"
  RMDir /r "$SMPROGRAMS\AI PROTOCOL Трилогия"
  RMDir /r "$INSTDIR"
  ; сохранения всех трёх игр лежат в %APPDATA%\aiprotocol-trilogy — их не трогаем
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\AIProtocolTrilogy"
  DeleteRegKey HKCU "Software\AIProtocolTrilogy"
SectionEnd
