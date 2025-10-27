@echo off
echo ========================================
echo Creating DATA folder structure...
echo ========================================
echo.

REM Create base directories
if not exist DATA mkdir DATA
if not exist DATA\Textbooks mkdir DATA\Textbooks
if not exist DATA\Courses mkdir DATA\Courses

REM Create course directories
mkdir "DATA\Courses\2.29 - Numerical Fluid Mechanics" 2>nul
mkdir "DATA\Courses\16.01 - Unified Engineering I" 2>nul
mkdir "DATA\Courses\16.02 - Unified Engineering II" 2>nul
mkdir "DATA\Courses\16.07 - Dynamics" 2>nul
mkdir "DATA\Courses\16.13 - Aerodynamics of Viscous Fluids" 2>nul
mkdir "DATA\Courses\16.20 - Structural Mechanics" 2>nul
mkdir "DATA\Courses\16.50 - Introduction to Propulsion Systems" 2>nul
mkdir "DATA\Courses\16.100 - Aerodynamics" 2>nul
mkdir "DATA\Courses\16.121 - Analytical Subsonic Aerodynamics" 2>nul
mkdir "DATA\Courses\16.333 - Aircraft Stability and Control" 2>nul
mkdir "DATA\Courses\16.346 - Astrodynamics" 2>nul

echo.
echo ========================================
echo Folder structure created!
echo ========================================
echo.
echo You can now place your course materials in:
echo   DATA\Courses\[course name]\
echo.
echo Textbook materials go in:
echo   DATA\Textbooks\
echo.
pause
