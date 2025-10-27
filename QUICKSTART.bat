@echo off
echo ========================================
echo RAG System - Quick Start Guide
echo ========================================
echo.
echo This will guide you through the initial setup.
echo.
echo Prerequisites:
echo   1. PostgreSQL 18 installed and running
echo   2. Ollama installed with models pulled
echo   3. Tesseract OCR installed
echo   4. Python 3.10+ installed
echo.
echo ========================================
echo.

pause

echo.
echo Step 1: Creating virtual environment...
echo ----------------------------------------
if exist venv (
    echo Virtual environment already exists.
) else (
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo Virtual environment created successfully!
)

echo.
echo Step 2: Activating virtual environment...
echo ----------------------------------------
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo ERROR: Failed to activate virtual environment.
    pause
    exit /b 1
)
echo Virtual environment activated!

echo.
echo Step 3: Installing Python dependencies...
echo ----------------------------------------
pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies.
    pause
    exit /b 1
)
echo Dependencies installed successfully!

echo.
echo Step 4: Setting up database...
echo ----------------------------------------
python setup_database.py
if errorlevel 1 (
    echo ERROR: Database setup failed.
    echo Make sure PostgreSQL is running!
    pause
    exit /b 1
)

echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo Next steps:
echo   1. Place your course materials in DATA/Courses/
echo   2. Run: embed.bat to generate embeddings
echo   3. Run: query.bat to start querying
echo.
echo For detailed instructions, see README.md
echo.
pause
