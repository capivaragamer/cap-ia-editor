@echo off
rem Deixa UM so OpenCV (o headless) nos ambientes virtuais do projeto.
rem O pacote opencv-python (completo) divide o modulo cv2 com o headless e conflita com o Qt do PySide6.
rem Rode uma vez, na pasta do projeto, depois de aplicar as correcoes.
setlocal
cd /d "%~dp0"

set ACHOU=0
for %%V in (.venv-build .venv venv) do (
  if exist "%%V\Scripts\python.exe" (
    set ACHOU=1
    echo.
    echo === Ambiente %%V
    "%%V\Scripts\python.exe" -m pip uninstall -y opencv-python opencv-contrib-python
    "%%V\Scripts\python.exe" -m pip install --force-reinstall --no-deps "opencv-python-headless>=4.9"
    "%%V\Scripts\python.exe" -m pip install "scenedetect[opencv-headless]>=0.6.4,<0.7"
    "%%V\Scripts\python.exe" -c "import cv2, scenedetect; print('OK: cv2', cv2.__version__, '| scenedetect', scenedetect.__version__)"
  )
)
if "%ACHOU%"=="0" echo Nao encontrei .venv-build, .venv ou venv nesta pasta. Rode este arquivo na pasta do projeto.

echo.
pause
