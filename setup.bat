@echo off
echo ========================================
echo E-Commerce Analytics - Windows Setup
echo ========================================

echo.
echo [1/5] Creating virtual environment...
python -m venv .venv
call .venv\Scripts\activate.bat

echo.
echo [2/5] Upgrading pip...
python -m pip install --upgrade pip

echo.
echo [3/5] Installing Python dependencies...
pip install -r requirements.txt

echo.
echo [4/5] Setting up dbt profiles...
if not exist "%USERPROFILE%\.dbt" mkdir "%USERPROFILE%\.dbt"
if not exist "%USERPROFILE%\.dbt\profiles.yml" (
    copy dbt\profiles.yml.example "%USERPROFILE%\.dbt\profiles.yml"
    echo Copied profiles.yml to ~/.dbt/profiles.yml
    echo IMPORTANT: Edit %USERPROFILE%\.dbt\profiles.yml with your project ID if needed.
) else (
    echo profiles.yml already exists at %USERPROFILE%\.dbt\profiles.yml — skipping.
)

echo.
echo [5/5] Installing dbt packages...
cd dbt
dbt deps
cd ..

echo.
echo ========================================
echo Setup complete!
echo ========================================
echo.
echo Next steps:
echo   1. Activate venv:  .venv\Scripts\activate
echo   2. Run dbt models: cd dbt ^&^& dbt run
echo   3. Run dbt tests:  cd dbt ^&^& dbt test
echo   4. Open notebooks: jupyter lab
echo.
pause
