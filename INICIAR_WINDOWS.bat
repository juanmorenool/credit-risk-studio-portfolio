@echo off
setlocal
cd /d "%~dp0"
set "PY=%USERPROFILE%\venv_data\Scripts\python.exe"
if exist ".venv\Scripts\python.exe" set "PY=%CD%\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo No se encontro venv_data ni .venv. Sigue las instrucciones en README.md.
  pause
  exit /b 1
)
echo Abre http://127.0.0.1:8501 en el navegador.
"%PY%" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
if errorlevel 1 pause
