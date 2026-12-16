@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo [CT2Reel] Creating Python environment...
python -m venv venv || (echo Python 3.10-3.12 is required: https://www.python.org/downloads/ & pause & exit /b 1)
call venv\Scripts\activate.bat
python -m pip install -q --upgrade pip
where nvidia-smi >nul 2>nul
if %errorlevel%==0 (
  echo [CT2Reel] NVIDIA GPU found - installing PyTorch with CUDA...
  pip install torch --index-url https://download.pytorch.org/whl/cu128
) else (
  echo [CT2Reel] No NVIDIA GPU - installing CPU PyTorch...
  pip install torch --index-url https://download.pytorch.org/whl/cpu
)
pip install -r requirements.txt
echo.
echo [CT2Reel] Done. Drag a DICOM folder or .nii.gz file onto make_reel.bat
pause
