@echo off
echo ========================================
echo RAG System - Query Tool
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

echo Starting interactive query mode...
echo.

python rag_query.py

echo.
pause
