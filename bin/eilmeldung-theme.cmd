@echo off
setlocal
for %%a in (%*) do (
    if /i "%%~a"=="-c" goto run
    if /i "%%~a"=="--config-dir" goto run
)
echo "%*" | findstr /i /c:"--config-dir=" >nul && goto run
set "OVERLAY=%LOCALAPPDATA%\terminal-theme-switch\eilmeldung"
if not exist "%OVERLAY%\config.toml" goto run
eilmeldung.exe -c "%OVERLAY%" %*
exit /b %ERRORLEVEL%
:run
eilmeldung.exe %*
