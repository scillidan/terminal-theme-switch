@echo off
setlocal
set "STATE=%LOCALAPPDATA%\terminal-theme-switch"
if exist "%STATE%\state.cmd" call "%STATE%\state.cmd"
if defined YAZI_CONFIG_HOME goto run
if not defined APPEARANCE goto run
if exist "%STATE%\yazi\%APPEARANCE%\" set "YAZI_CONFIG_HOME=%STATE%\yazi\%APPEARANCE%"
:run
yazi.exe %*
