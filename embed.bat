@echo off
echo ========================================
echo RAG System - Embedding Generation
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

echo Starting embedding generation...
echo This may take 10-30 minutes depending on your data.
echo.

python embed_courses.py

echo.
echo ========================================
echo Embedding Generation Complete
echo ========================================
echo.
pause
