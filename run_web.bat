@echo off
cd /d "%~dp0"
if exist "%LocalAppData%\Programs\Python\Python311\python.exe" (
  "%LocalAppData%\Programs\Python\Python311\python.exe" web.py
  goto end
)
py -3.11 web.py
if errorlevel 1 (
  echo.
  echo Khong tim thay Python 3.11. Cai Python va cac goi trong requirements.txt roi chay lai.
  pause
)
:end
