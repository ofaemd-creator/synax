@echo off
title Synax SMZ App
setlocal
set SCRIPT_DIR=%~dp0
if exist "%SCRIPT_DIR%smz_folder_app.py" (
  set APP_PY=%SCRIPT_DIR%smz_folder_app.py
) else (
  set APP_PY=%SCRIPT_DIR%..\..\src\synax\smz_folder_app.py
)
where py >nul 2>&1
if %errorlevel%==0 (
  py -3 "%APP_PY%" %*
) else (
  python "%APP_PY%" %*
)
endlocal
