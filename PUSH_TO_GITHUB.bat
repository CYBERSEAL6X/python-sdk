@echo off
echo.
echo ================================================
echo   PUSH CYBERSEAL6X SDK TO GITHUB
echo ================================================
echo.

cd /d "%~dp0"

echo [1/6] Checking if git is installed...
git --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Git is not installed!
    echo Download from: https://git-scm.com/download/win
    pause
    exit /b 1
)
echo OK: Git is installed
echo.

echo [2/6] Initializing git repository...
if not exist .git (
    git init
    echo OK: Git repository initialized
) else (
    echo OK: Git repository already exists
)
echo.

echo [3/6] Adding all files...
git add .
echo OK: Files added
echo.

echo [4/6] Creating commit...
git commit -m "Initial release v1.0.0 - Published to PyPI"
echo OK: Commit created
echo.

echo [5/6] Setting up remote...
echo.
echo IMPORTANT: You need to create a GitHub repository first!
echo.
echo 1. Go to: https://github.com/new
echo 2. Repository name: python-sdk
echo 3. Description: Official Python SDK for CyberSeal6x Prompt Security API
echo 4. Public repository
echo 5. DO NOT initialize with README
echo 6. Click "Create repository"
echo.
echo After creating the repo, GitHub will show you a URL like:
echo https://github.com/YOUR_USERNAME/python-sdk.git
echo.
set /p GITHUB_URL="Enter your GitHub repository URL: "

if "%GITHUB_URL%"=="" (
    echo ERROR: No URL provided
    pause
    exit /b 1
)

git remote add origin %GITHUB_URL% 2>nul
if errorlevel 1 (
    echo Remote already exists, updating...
    git remote set-url origin %GITHUB_URL%
)
echo OK: Remote configured
echo.

echo [6/6] Pushing to GitHub...
git branch -M main
git push -u origin main

if errorlevel 1 (
    echo.
    echo ERROR: Push failed!
    echo.
    echo Common issues:
    echo 1. Wrong repository URL
    echo 2. Need to authenticate with GitHub
    echo 3. Repository already has content
    echo.
    echo Try these commands manually:
    echo   git remote -v
    echo   git push -u origin main --force
    echo.
    pause
    exit /b 1
)

echo.
echo ================================================
echo   SUCCESS! SDK IS NOW ON GITHUB!
echo ================================================
echo.
echo Your repository is live at:
echo %GITHUB_URL%
echo.
echo Next steps:
echo 1. Visit your repo and verify files are there
echo 2. Add repository secrets for CI/CD:
echo    - Go to Settings ^> Secrets ^> Actions
echo    - Add: PYPI_API_TOKEN (your PyPI token)
echo 3. Create your first release:
echo    - Go to Releases ^> Create new release
echo    - Tag: v1.0.0
echo    - Title: v1.0.0 - Initial Release
echo.
pause
