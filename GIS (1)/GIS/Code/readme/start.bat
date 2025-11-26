@echo off
REM Script khởi động hệ thống cho Windows

echo ===============================================
echo   HỆ THỐNG ĐÁNH GIÁ RỦI RO NGẬP LỤT
echo ===============================================
echo.

REM Kiểm tra Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python chưa được cài đặt!
    pause
    exit /b 1
)

echo ✅ Python đã sẵn sàng
echo.

REM Cài đặt dependencies
echo 📦 Cài đặt dependencies...
pip install -r requirements.txt
echo.

REM Kiểm tra dữ liệu
echo 📊 Kiểm tra dữ liệu...
if not exist "data\flood_prone_dem.npy" (
    echo ⚠️ Dữ liệu chưa có. Đang tạo...
    cd backend
    python generate_sample_data.py
    cd ..
) else (
    echo ✅ Dữ liệu đã sẵn sàng
)
echo.

REM Khởi động server
echo 🚀 Khởi động server...
echo ===============================================
cd backend
python app.py
