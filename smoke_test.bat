@echo off
call "%~dp0run_all.bat" --smoke %*
exit /b %ERRORLEVEL%
