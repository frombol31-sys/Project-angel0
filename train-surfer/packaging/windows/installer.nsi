; Установщик «Зацепер» для Windows 10/11 (64 бит, без прав администратора).
; Ставит самостоятельное приложение: своё окно на встроенном движке, браузер не нужен.
Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
Name "Зацепер"
OutFile "${OUTDIR}\Zaceper-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\Zaceper"
InstallDirRegKey HKCU "Software\Zaceper" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
BrandingText "Зацепер ${VER}"
VIProductVersion "${VER}.0"
VIAddVersionKey "ProductName" "Зацепер"
VIAddVersionKey "FileDescription" "Установка игры «Зацепер»"
VIAddVersionKey "FileVersion" "${VER}"
VIAddVersionKey "ProductVersion" "${VER}"

!define MUI_ICON "..\icon\zaceper.ico"
!define MUI_UNICON "..\icon\zaceper.ico"
!define MUI_WELCOMEPAGE_TITLE "Установка «Зацепер» ${VER}"
!define MUI_WELCOMEPAGE_TEXT "Симулятор зацепера на поездах. Игра ставится как отдельное приложение — браузер и интернет не нужны.$\r$\n$\r$\nЭто игра. На настоящей железной дороге за такое платят жизнью.$\r$\n$\r$\nНажми «Далее», чтобы продолжить."
!define MUI_FINISHPAGE_RUN "$INSTDIR\Zaceper.exe"
!define MUI_FINISHPAGE_RUN_TEXT "Запустить «Зацепер»"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Russian"

Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "«Зацепер» работает только на 64-битной Windows 10/11."
    Abort
  ${EndIf}
FunctionEnd

Section "Игра"
  ; закрываем запущенную игру, иначе файлы заняты
  nsExec::Exec 'taskkill /IM Zaceper.exe /F'
  ; старая версия (запуск через браузер) — убираем её файлы
  RMDir /r "$INSTDIR\game"
  RMDir /r "$INSTDIR\resources"
  RMDir /r "$INSTDIR\locales"
  SetOutPath "$INSTDIR"
  File /r "${STAGE}\*.*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortCut "$DESKTOP\Зацепер.lnk" "$INSTDIR\Zaceper.exe" "" "$INSTDIR\zaceper.ico"
  CreateDirectory "$SMPROGRAMS\Зацепер"
  CreateShortCut "$SMPROGRAMS\Зацепер\Зацепер.lnk" "$INSTDIR\Zaceper.exe" "" "$INSTDIR\zaceper.ico"
  CreateShortCut "$SMPROGRAMS\Зацепер\Удалить.lnk" "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\Zaceper" "InstallDir" "$INSTDIR"
  !define UK "Software\Microsoft\Windows\CurrentVersion\Uninstall\Zaceper"
  WriteRegStr HKCU "${UK}" "DisplayName" "Зацепер"
  WriteRegStr HKCU "${UK}" "DisplayVersion" "${VER}"
  WriteRegStr HKCU "${UK}" "Publisher" "Зацепер"
  WriteRegStr HKCU "${UK}" "DisplayIcon" "$INSTDIR\Zaceper.exe"
  WriteRegStr HKCU "${UK}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegDWORD HKCU "${UK}" "NoModify" 1
  WriteRegDWORD HKCU "${UK}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  nsExec::Exec 'taskkill /IM Zaceper.exe /F'
  Delete "$DESKTOP\Зацепер.lnk"
  RMDir /r "$SMPROGRAMS\Зацепер"
  RMDir /r "$INSTDIR"
  ; сохранения (прогресс, деньги, концовки) лежат в %APPDATA%\zaceper — их не трогаем
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Zaceper"
  DeleteRegKey HKCU "Software\Zaceper"
SectionEnd
