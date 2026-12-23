@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto dependencies

where py >nul 2>nul
if errorlevel 1 goto localpython
py -3.11 -m venv .venv
if not errorlevel 1 goto dependencies

:localpython
if not exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" goto missingpython
"%LOCALAPPDATA%\Programs\Python\Python311\python.exe" -m venv .venv
if errorlevel 1 goto failed

:dependencies
".venv\Scripts\python.exe" -c "import streamlit" >nul 2>nul
if not errorlevel 1 goto launch
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed

:launch
".venv\Scripts\python.exe" -m streamlit run app.py --server.address localhost
if errorlevel 1 goto failed
exit /b 0

:missingpython
echo Python 3.11 est requis. Installe-le, puis relance ce fichier.
pause
exit /b 1

:failed
echo JardinBot n'a pas pu demarrer. Consulte les instructions du README.
pause
exit /b 1
