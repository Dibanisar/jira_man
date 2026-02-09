@echo off
REM Run all tests for the Jira & BRS Client Assistant

echo 🧪 Running Jira ^& BRS Client Assistant Tests
echo ==============================================

REM Run unit tests
echo.
echo 📋 Running unit tests...
pytest tests/test_validation.py tests/test_error_handling.py -v

REM Run property-based tests
echo.
echo 🔍 Running property-based tests (100 iterations)...
pytest tests/test_property_based.py -v --hypothesis-show-statistics

REM Run integration tests
echo.
echo 🔗 Running integration tests...
pytest tests/test_integration.py -v

REM Generate coverage report
echo.
echo 📊 Generating coverage report...
pytest tests/ --cov=src --cov-report=html --cov-report=term

echo.
echo ✅ All tests complete!
echo 📄 Coverage report available at: htmlcov/index.html
