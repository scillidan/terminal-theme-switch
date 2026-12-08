@echo off
setlocal
cd /d "%~dp0.."
python -m unittest discover -s tests -v || exit /b 1
python -m compileall -q terminal-theme-switch.py diagnose.py tests
