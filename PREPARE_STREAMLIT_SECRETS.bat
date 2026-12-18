@echo off
setlocal
cd /d "%~dp0"
title SIGNOVA V15 - Private Cloud Setup
where python >nul 2>&1
if errorlevel 1 (
    echo Python not found. Open Anaconda Prompt and run this batch file from there.
    pause
    exit /b 1
)
python -c "import psycopg" >nul 2>&1
if errorlevel 1 (
    python -m pip install "psycopg[binary]>=3.2,<4"
    if errorlevel 1 (
        echo Could not install the PostgreSQL driver.
        pause
        exit /b 1
    )
)
python "%~dp0prepare_streamlit_secrets.py"
if errorlevel 1 (
    echo Setup not completed. Check the message above and retry.
    pause
    exit /b 1
)
echo.
echo Private configuration saved. Open .streamlit\secrets.toml locally.
echo Copy its two lines to Streamlit App settings - Secrets.
echo NEVER upload secrets.toml or share its contents.
pause
