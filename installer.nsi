; Turbo Downloader installer (NSIS) - Arabic / English
; Build: makensis installer.nsi   (after PyInstaller has produced dist\TurboDownloader)
Unicode true
ManifestDPIAware true
SetCompressor /SOLID lzma
SetCompressorDictSize 64

!define APPNAME "Turbo Downloader"
!ifndef APPVER
  !define APPVER "1.0.0"
!endif
!define APPEXE "TurboDownloader.exe"
!define REGKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\TurboDownloader"
!ifndef DISTDIR
  !define DISTDIR "dist\TurboDownloader"
!endif
!ifndef OUTFILE
  !define OUTFILE "installer_output\TurboDownloader-Setup.exe"
!endif

Name "${APPNAME}"
OutFile "${OUTFILE}"
InstallDir "$LOCALAPPDATA\Programs\Turbo Downloader"
InstallDirRegKey HKCU "${REGKEY}" "InstallLocation"
RequestExecutionLevel user
BrandingText "${APPNAME} ${APPVER}"
VIProductVersion "1.0.0.0"
VIAddVersionKey /LANG=1033 "ProductName" "${APPNAME}"
VIAddVersionKey /LANG=1033 "FileDescription" "${APPNAME} Setup"
VIAddVersionKey /LANG=1033 "FileVersion" "${APPVER}"
VIAddVersionKey /LANG=1033 "ProductVersion" "${APPVER}"
VIAddVersionKey /LANG=1033 "LegalCopyright" "Turbo Downloader"

!include "MUI2.nsh"
!define MUI_ICON "icon.ico"
!define MUI_UNICON "icon.ico"
!define MUI_ABORTWARNING
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "$(RunNow)"
!define MUI_FINISHPAGE_RUN_FUNCTION LaunchApp

; نافذة اختيار اللغة في أول التثبيت / language selection dialog
!define MUI_LANGDLL_ALWAYSSHOW
!define MUI_LANGDLL_WINDOWTITLE "Turbo Downloader"
!define MUI_LANGDLL_INFO "Please select a language.$\r$\nمن فضلك اختار اللغة."
!define MUI_LANGDLL_REGISTRY_ROOT HKCU
!define MUI_LANGDLL_REGISTRY_KEY "Software\TurboDownloader"
!define MUI_LANGDLL_REGISTRY_VALUENAME "InstallerLanguage"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Arabic"
!insertmacro MUI_RESERVEFILE_LANGDLL

; ------------------------------------------------------------ النصوص / strings
LangString SecMainName   ${LANG_ENGLISH} "Turbo Downloader (required)"
LangString SecMainName   ${LANG_ARABIC}  "البرنامج (مطلوب)"
LangString SecDeskName   ${LANG_ENGLISH} "Desktop shortcut"
LangString SecDeskName   ${LANG_ARABIC}  "اختصار على سطح المكتب"
LangString SecStartName  ${LANG_ENGLISH} "Start with Windows (in the tray)"
LangString SecStartName  ${LANG_ARABIC}  "تشغيل مع بدء ويندوز (في الخلفية)"
LangString RunNow        ${LANG_ENGLISH} "Launch Turbo Downloader now"
LangString RunNow        ${LANG_ARABIC}  "تشغيل Turbo Downloader الآن"
LangString LnkExt        ${LANG_ENGLISH} "Browser extension"
LangString LnkExt        ${LANG_ARABIC}  "إضافة المتصفح"
LangString LnkUninst     ${LANG_ENGLISH} "Uninstall Turbo Downloader"
LangString LnkUninst     ${LANG_ARABIC}  "إزالة البرنامج"
LangString DescMain      ${LANG_ENGLISH} "The program files, Start Menu shortcuts and uninstaller."
LangString DescMain      ${LANG_ARABIC}  "ملفات البرنامج واختصارات قائمة ابدأ وأداة الإزالة."
LangString DescDesk      ${LANG_ENGLISH} "Put a Turbo Downloader icon on the desktop."
LangString DescDesk      ${LANG_ARABIC}  "أيقونة للبرنامج على سطح المكتب."
LangString DescStart     ${LANG_ENGLISH} "Run quietly in the tray when Windows starts, ready to catch links."
LangString DescStart     ${LANG_ARABIC}  "يشتغل في الخلفية جنب الساعة أول ما ويندوز يفتح، جاهز يلقط الروابط."

Function .onInit
  !insertmacro MUI_LANGDLL_DISPLAY
FunctionEnd

Function un.onInit
  !insertmacro MUI_UNGETLANGUAGE
FunctionEnd

Function LaunchApp
  Exec '"$INSTDIR\${APPEXE}"'
FunctionEnd

!macro StopApp
  ; قفل البرنامج لو شغال (للتحديث أو الإزالة) / close the app if running
  nsExec::Exec 'taskkill /F /IM ${APPEXE}'
  Sleep 800
!macroend

Section "$(SecMainName)" SecMain
  SectionIn RO
  !insertmacro StopApp
  SetOutPath "$INSTDIR"
  RMDir /r "$INSTDIR\_internal"
  File /r "${DISTDIR}\*"
  File "icon.ico"
  SetOutPath "$INSTDIR\browser_extension"
  File /r "browser_extension\*"
  SetOutPath "$INSTDIR"
  File "README.md"

  ; لغة البرنامج = اللغة اللي اتختارت في التثبيت / app language = installer language
  FileOpen $0 "$INSTDIR\language.txt" w
  StrCmp $LANGUAGE ${LANG_ARABIC} 0 +3
    FileWrite $0 "ar"
    Goto +2
  FileWrite $0 "en"
  FileClose $0

  CreateDirectory "$SMPROGRAMS\${APPNAME}"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\${APPNAME}.lnk" "$INSTDIR\${APPEXE}"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\$(LnkExt).lnk" "$INSTDIR\browser_extension"
  CreateShortcut "$SMPROGRAMS\${APPNAME}\$(LnkUninst).lnk" "$INSTDIR\uninstall.exe"

  WriteUninstaller "$INSTDIR\uninstall.exe"
  WriteRegStr HKCU "${REGKEY}" "DisplayName" "${APPNAME}"
  WriteRegStr HKCU "${REGKEY}" "DisplayVersion" "${APPVER}"
  WriteRegStr HKCU "${REGKEY}" "Publisher" "Turbo Downloader"
  WriteRegStr HKCU "${REGKEY}" "DisplayIcon" "$INSTDIR\${APPEXE}"
  WriteRegStr HKCU "${REGKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${REGKEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegDWORD HKCU "${REGKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${REGKEY}" "NoRepair" 1
  WriteRegDWORD HKCU "${REGKEY}" "EstimatedSize" 300000
SectionEnd

Section "$(SecDeskName)" SecDesktop
  CreateShortcut "$DESKTOP\${APPNAME}.lnk" "$INSTDIR\${APPEXE}"
SectionEnd

Section /o "$(SecStartName)" SecStartup
  CreateShortcut "$SMSTARTUP\${APPNAME}.lnk" "$INSTDIR\${APPEXE}" "--minimized"
SectionEnd

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SecMain} $(DescMain)
  !insertmacro MUI_DESCRIPTION_TEXT ${SecDesktop} $(DescDesk)
  !insertmacro MUI_DESCRIPTION_TEXT ${SecStartup} $(DescStart)
!insertmacro MUI_FUNCTION_DESCRIPTION_END

Section "Uninstall"
  !insertmacro StopApp
  Delete "$DESKTOP\${APPNAME}.lnk"
  Delete "$SMSTARTUP\${APPNAME}.lnk"
  RMDir /r "$SMPROGRAMS\${APPNAME}"
  RMDir /r "$INSTDIR\_internal"
  RMDir /r "$INSTDIR\browser_extension"
  Delete "$INSTDIR\${APPEXE}"
  Delete "$INSTDIR\deno.exe"
  Delete "$INSTDIR\icon.ico"
  Delete "$INSTDIR\README.md"
  Delete "$INSTDIR\language.txt"
  Delete "$INSTDIR\uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "${REGKEY}"
  DeleteRegKey HKCU "Software\TurboDownloader"
  ; ملفاتك اللي حملتها والإعدادات مش بتتمسح / your downloads and settings are kept
SectionEnd
