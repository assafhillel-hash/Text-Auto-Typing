@echo off
cd /d "%~dp0"
> build_log.txt echo Building type_text.exe with PyInstaller...
set PY=
where py >nul 2>nul && set PY=py -3
if not defined PY where python >nul 2>nul && set PY=python
if not defined PY (>>build_log.txt echo Python not found & type build_log.txt & pause & exit /b 1)
>>build_log.txt 2>&1 %PY% -m pip install --upgrade pyinstaller
>>build_log.txt 2>&1 %PY% -m PyInstaller --onefile --windowed --name type_text type_text.pyw
if exist "dist\type_text.exe" (copy /y "dist\type_text.exe" "type_text.exe" >>build_log.txt 2>&1 & >>build_log.txt echo BUILD OK) else (>>build_log.txt echo BUILD FAILED)
type build_log.txt
pause
