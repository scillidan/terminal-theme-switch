@echo off
setlocal
set "STATE=%LOCALAPPDATA%\terminal-theme-switch"
if exist "%STATE%\state.cmd" call "%STATE%\state.cmd"
if defined OPENCODE_CLI_CONFIG_CONTENT goto run
if not defined APPEARANCE goto run
set "OPENCODE_CLI_CONFIG_CONTENT={"theme":{"mode":"%APPEARANCE%"}}"
:run
opencode.exe %*
