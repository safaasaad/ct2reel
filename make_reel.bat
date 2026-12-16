@echo off
chcp 65001 >nul
cd /d "%~dp0"
if "%~1"=="" (
  echo Drag a DICOM folder or a .nii/.nii.gz file onto this file.
  pause & exit /b 1
)
call venv\Scripts\activate.bat
set "OUT=%~dp0output\%~n1"
python run.py --input "%~1" --out "%OUT%" %2 %3 %4
if %errorlevel%==0 explorer "%OUT%"
pause
