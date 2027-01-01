@echo off
rem The same as "start", for Windows. PowerShell finds this one when you type ./start
cd /d "%~dp0" && python -m body %*
