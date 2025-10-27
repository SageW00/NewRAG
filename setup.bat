@echo off
echo ========================================
echo RAG System - Database Setup
echo ========================================
echo.

REM Check if virtual environment is activated
if not defined VIRTUAL_ENV (
    echo ERROR: Virtual environment not activated!
    echo Please run: venv\Scripts\activate
    echo Then run this script again.
    echo.
    pause
    exit /b 1
)

echo Running database setup...
echo.

python setup_database.py

echo.
echo ========================================
echo Setup Complete
echo ========================================
echo.
pause
