#!/bin/bash

# Script khởi động hệ thống

echo "🌊 HỆ THỐNG ĐÁNH GIÁ RỦI RO NGẬP LỤT"
echo "======================================"
echo ""

# Kiểm tra Python
if ! command -v python3 &> /dev/null
then
    echo "❌ Python3 chưa được cài đặt!"
    exit 1
fi

echo "✅ Python3: $(python3 --version)"

# Kiểm tra dependencies
echo ""
echo "📦 Kiểm tra dependencies..."
if ! python3 -c "import flask" &> /dev/null; then
    echo "⚠️  Flask chưa được cài đặt. Đang cài đặt..."
    pip3 install -r requirements.txt
else
    echo "✅ Dependencies đã sẵn sàng"
fi

# Kiểm tra dữ liệu
echo ""
echo "📊 Kiểm tra dữ liệu..."
if [ ! -f "data/flood_prone_dem.npy" ]; then
    echo "⚠️  Dữ liệu chưa có. Đang tạo..."
    cd backend
    python3 generate_sample_data.py
    cd ..
else
    echo "✅ Dữ liệu đã sẵn sàng"
fi

# Khởi động server
echo ""
echo "🚀 Khởi động server..."
echo "======================================"
cd backend
python3 app.py
