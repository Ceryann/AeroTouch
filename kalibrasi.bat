@echo off
cd /d "%~dp0"
call "%~dp0_env.bat"
echo KALIBRASI: ikuti instruksi di jendela kamera. q / ESC = batal.
".venv\Scripts\python.exe" -m aerotouch --calibrate
echo.
pause
