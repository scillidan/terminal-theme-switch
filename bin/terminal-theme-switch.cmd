@echo off
REM Internal entry point for triggers (Zellij). Not a user-facing CLI.
set "PYTHONPATH=%~dp0..;%PYTHONPATH%"
python -m terminal_theme_switch.core %*
