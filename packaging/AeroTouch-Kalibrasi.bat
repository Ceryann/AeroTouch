@echo off
cd /d "%~dp0"
echo KALIBRASI: ikuti instruksi di jendela kamera. q / ESC = batal.
AeroTouch.exe --calibrate
echo.
pause
