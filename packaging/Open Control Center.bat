@echo off
title ERPNext on Windows
cd /d "%~dp0\.."
start "" "runtime\venv311\Scripts\pythonw.exe" "src\fwp\control_center.py"

