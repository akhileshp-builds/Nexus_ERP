@echo off
setlocal enabledelayedexpansion

echo ============================================
echo   Nexus-ERP Local Development Launcher
echo ============================================
echo.

set "ROOT_DIR=%~dp0"
set "BACKEND_DIR=%ROOT_DIR%backend"
set "FRONTEND_DIR=%ROOT_DIR%frontend"

REM 1. Check Python
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo         Install Python 3.12+ and try again.
    pause
    exit /b 1
)

REM 2. Check Node.js and npm
where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH.
    echo         Install Node.js 20 LTS+ and try again.
    pause
    exit /b 1
)

where npm >nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm is not installed or not in PATH.
    pause
    exit /b 1
)

REM 3. Check backend virtual environment
set "VENV_PYTHON=%BACKEND_DIR%\.venv\Scripts\python.exe"
if not exist "%VENV_PYTHON%" (
    echo [INFO] Backend virtual environment not found at backend\.venv.
    echo [INFO] Creating virtual environment...
    python -m venv "%BACKEND_DIR%\.venv"
    if errorlevel 1 (
        echo [ERROR] Failed to create backend virtual environment.
        pause
        exit /b 1
    )
)

REM 4. Check backend dependencies
"%VENV_PYTHON%" -c "import django, rest_framework" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing backend dependencies from backend\requirements.txt...
    "%VENV_PYTHON%" -m pip install --upgrade pip
    "%VENV_PYTHON%" -m pip install -r "%BACKEND_DIR%\requirements.txt"
    if errorlevel 1 (
        echo [ERROR] Failed to install backend dependencies.
        pause
        exit /b 1
    )
)

REM 5. Check backend .env
if not exist "%BACKEND_DIR%\.env" (
    echo [ERROR] backend\.env not found!
    echo         Copy backend\.env.example to backend\.env and configure your
    echo         PostgreSQL credentials, DJANGO_SECRET_KEY, and Supabase settings.
    pause
    exit /b 1
)

REM 6. Check frontend node_modules
if not exist "%FRONTEND_DIR%\node_modules" (
    echo [INFO] Installing frontend dependencies...
    pushd "%FRONTEND_DIR%"
    call npm install
    if errorlevel 1 (
        popd
        echo [ERROR] Failed to install frontend dependencies.
        pause
        exit /b 1
    )
    popd
)

REM 7. Check frontend .env
if not exist "%FRONTEND_DIR%\.env" (
    echo [WARN] frontend\.env not found.
    echo        Recommended: copy frontend\.env.example to frontend\.env
    echo        (Frontend will default to http://127.0.0.1:8000/api/v1).
    echo.
)

REM 8. Verify Django configuration
echo [INFO] Running Django system check...
pushd "%BACKEND_DIR%"
"%VENV_PYTHON%" manage.py check
if errorlevel 1 (
    popd
    echo [ERROR] Django system check failed. Check backend\.env and database settings.
    pause
    exit /b 1
)
popd

echo.
echo [INFO] Note: Make sure your PostgreSQL database is reachable and migrations
echo        have been applied (python manage.py migrate).
echo.

REM 9. Start Django backend and Vite frontend in separate windows
echo [INFO] Starting Django backend server...
start "Nexus-ERP Backend (Django)" cmd /k "cd /d "%BACKEND_DIR%" && "%VENV_PYTHON%" manage.py runserver 127.0.0.1:8000"

echo [INFO] Starting Vite frontend server...
start "Nexus-ERP Frontend (Vite)" cmd /k "cd /d "%FRONTEND_DIR%" && npm run dev"

echo.
echo ============================================
echo   Nexus-ERP servers launched!
echo   Frontend : http://127.0.0.1:5173/
echo   Backend  : http://127.0.0.1:8000/api/v1/
echo   Admin    : http://127.0.0.1:8000/admin/
echo   API Docs : http://127.0.0.1:8000/api/docs/
echo ============================================
echo.
pause
