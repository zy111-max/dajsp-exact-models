@echo off
call "%~dp0run_all.bat" --preflight %*
exit /b %ERRORLEVEL%
