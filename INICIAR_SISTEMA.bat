@echo off
title HDC Tecnico - Versao Portatil
:: Define o caminho para o Python portátil (ajuste o nome da pasta se necessário)
set PYTHON_PATH=%~dp0WPy64-313110\WinPythondot-64bit-3.13.11.0.md
set PATH=%PYTHON_PATH%;%PYTHON_PATH%\Scripts;%PATH%

echo Verificando dependencias...
python -m pip install -r requirements.txt

echo Iniciando Dashboard...
python -m streamlit run app.py
pause