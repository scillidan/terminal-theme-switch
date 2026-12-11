@echo off
REM Parked Alacritty bridge: prints nothing, launches Alacritty with the theme
REM file the legacy adapter generated. Replaced by the standalone port.
setlocal
set "TTS=%~dp0..\..\.."
set "PYTHONPATH=%TTS%;%PYTHONPATH%"
for /f "usebackq delims=" %%p in (`python -m legacy.alacritty.apply 2^>nul`) do set "ALACRITTY_THEME=%%p"
if not defined ALACRITTY_THEME (
    echo alacritty-theme.cmd: no theme from the legacy adapter >&2
    exit /b 1
)
set "ALACRITTY_THEME=%ALACRITTY_THEME:\=/%"

REM Keep --option unquoted and attached: cmd passes outer quotes to Alacritty.
alacritty.exe --option=general.import=['%ALACRITTY_THEME%'] %*
