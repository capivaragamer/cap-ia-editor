@echo off
chcp 65001 >nul
title AI AUTO EDITOR 4.0 - instalar e abrir
cd /d "%~dp0"
echo ================================================================
echo  AI AUTO EDITOR 4.0 - preparando tudo para voce
echo  Vai baixar as dependencias e gerar o programa para o Windows.
echo  Na primeira vez leva de 15 a 30 minutos. NAO feche esta janela.
echo ================================================================
echo.
py -3.12 --version >nul 2>nul
if errorlevel 1 goto sem_python
echo Python 3.12 encontrado.
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\build_exe.ps1" -SkipTests -NoInstaller
if errorlevel 1 goto falhou
if not exist "%~dp0dist\AIAutoEditor\AIAutoEditor.exe" goto falhou
echo.
echo ================================================================
echo  PRONTO! O programa esta em: dist\AIAutoEditor\AIAutoEditor.exe
echo  Abrindo agora. Nas proximas vezes, abra esse arquivo direto.
echo ================================================================
start "" "%~dp0dist\AIAutoEditor\AIAutoEditor.exe"
echo.
pause
exit /b 0

:sem_python
echo.
echo [ERRO] Python 3.12 nao foi encontrado neste computador.
echo Instale o Python 3.12 de 64 bits em python.org/downloads, marque "Add python.exe to PATH"
echo e rode este arquivo de novo.
echo.
pause
exit /b 1

:falhou
echo.
echo [ERRO] O programa nao foi gerado. Copie as ultimas linhas desta janela
echo e envie para o Claude.
echo.
pause
exit /b 1
