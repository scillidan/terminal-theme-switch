@echo off
setlocal
set "PYTHONPATH=%~dp0..;%PYTHONPATH%"
python -m terminal_theme_switch.core apply >nul 2>nul
tasklist | findstr /i "keypirinha" >nul && exit /b 0
keypirinha.exe %*
