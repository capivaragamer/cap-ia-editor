@echo off
chcp 65001 >nul
title AI AUTO EDITOR - diagnostico de IA e GPU
cd /d "%~dp0"
echo Verificando GPU, CUDA, Whisper e Ollama. Pode levar de 1 a 3 minutos...
echo.
if exist ".venv-build\Scripts\python.exe" (
  ".venv-build\Scripts\python.exe" -m ai.diagnostico %*
) else if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m ai.diagnostico %*
) else (
  python -m ai.diagnostico %*
)
echo.
echo O relatorio ficou salvo em %%APPDATA%%\AIAutoEditor\logs\diagnostico_ia.txt
echo Envie o conteudo dele para o Claude.
pause
