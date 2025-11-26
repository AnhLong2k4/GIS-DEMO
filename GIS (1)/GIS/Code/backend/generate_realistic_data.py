"""
Script tải và xử lý DEM thực từ nguồn mở
Sử dụng dữ liệu SRTM 30m từ OpenTopography hoặc tạo từ dữ liệu mẫu thực tế
"""

import numpy as np
import json
import os
from urllib.request import urlretrieve
import gzip
import shutil

def download_srtm_tile(lat, lon, output_dir='srtm_data'):
    """
    Tải SRTM tile từ OpenTopography
    
    Args:
        lat: Latitude (độ)
        lon: Longitude (độ)
        output_dir: Thư mục lưu file tải về
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Format tên file SRTM
    lat_str = f"N{int(lat):02d}" if lat >= 0 else f"S{abs(int(lat)):02d}"
    lon_str = f"E{int(lon):03d}" if lon >= 0 else f"W{abs(int(lon)):03d}"
    
    filename = f"{lat_str}{lon_str}.hgt"
    filepath = os.path.join(output_dir, filename)
    
    print(f"📥 Đang tải SRTM tile: {filename}")
    print(f"   Note: Cần có kết nối internet và có thể mất vài phút...")
    
    # URL từ USGS hoặc các nguồn khác
    # Lưu ý: Cần đăng ký tài khoản và API key cho một số nguồn
    print(f"   ⚠️  Cần tải thủ công từ: https://earthexplorer.usgs.gov/")
    print(f"   Hoặc: https://dwtkns.com/srtm30m/")
    
    return filepath

def create_realistic_dem_hcmc(size=100):
    """
    Tạo DEM mô phỏng thực tế cho khu vực TPHCM
    Dựa trên đặc điểm địa hình thực tế:
    - Độ cao: 0-10m (đồng bằng sông Cửu Long)
    - Gần sông Sài Gòn: độ cao thấp hơn
    - Có một số khu vực cao hơn (Thủ Đức, Bình Thạnh)
    """
    print("🗺️  Tạo DEM mô phỏng TPHCM...")
    
    x = np.linspace(0, 1, size)
    y = np.linspace(0, 1, size)
    X, Y = np.meshgrid(x, y)
    
    # Base elevation: 2-8m (đặc trưng TPHCM)
    dem = 5 + 2 * np.sin(X * np.pi) * np.cos(Y * np.pi)
    
    # Sông Sài Gòn (chạy qua giữa): tạo vùng thấp
    river_distance = np.abs(Y - 0.5)
    river_effect = np.exp(-river_distance * 10) * 3
    dem -= river_effect
    
    # Khu vực Quận 1, 3, 5 (trung tâm): thấp hơn
    center_x = (X - 0.4) ** 2
    center_y = (Y - 0.5) ** 2
    center_region = np.exp(-(center_x + center_y) * 20)
    dem -= center_region * 2
    
    # Khu vực Thủ Đức, Bình Thạnh: cao hơn một chút
    east_region = X > 0.6
    dem[east_region] += 1.5
    
    # Thêm các vùng trũng nhỏ (mô phỏng khu vực hay ngập)
    np.random.seed(42)
    for i in range(8):
        cx, cy = np.random.uniform(0.2, 0.8, 2)
        radius = np.random.uniform(0.08, 0.15)
        depression_depth = np.random.uniform(1.5, 2.5)
        
        for yi in range(size):
            for xi in range(size):
                dx = X[yi, xi] - cx
                dy = Y[yi, xi] - cy
                dist = np.sqrt(dx**2 + dy**2)
                if dist < radius:
                    dem[yi, xi] -= (1 - dist/radius) * depression_depth
    
    # Thêm biến động nhỏ (micro-topography)
    dem += np.random.randn(size, size) * 0.2
    
    # Đảm bảo không có giá trị âm
    dem = np.maximum(dem, 0.5)
    
    print(f"   ✅ Độ cao min: {np.min(dem):.2f}m")
    print(f"   ✅ Độ cao max: {np.max(dem):.2f}m")
    print(f"   ✅ Độ cao TB: {np.mean(dem):.2f}m")
    
    return dem

def create_realistic_dem_dalat(size=100):
    """
    Tạo DEM mô phỏng thực tế cho khu vực Đà Lạt
    Dựa trên đặc điểm địa hình thực tế:
    - Độ cao: 1400-1600m (cao nguyên)
    - Nhiều đồi núi
    - Độ dốc cao
    """
    print("🗺️  Tạo DEM mô phỏng Đà Lạt...")
    
    x = np.linspace(0, 1, size)
    y = np.linspace(0, 1, size)
    X, Y = np.meshgrid(x, y)
    
    # Base elevation: 1450-1550m (Đà Lạt thực tế)
    dem = 1500 + 30 * np.sin(X * 2 * np.pi) * np.cos(Y * 2 * np.pi)
    
    # Thêm gradient (địa hình dốc từ tây sang đông)
    dem += X * 50 - 25
    dem += Y * 30 - 15
    
    # Thêm các đồi (7-10 đồi)
    np.random.seed(123)
    for i in range(9):
        cx, cy = np.random.uniform(0.1, 0.9, 2)
        radius = np.random.uniform(0.12, 0.25)
        height = np.random.uniform(20, 50)
        
        for yi in range(size):
            for xi in range(size):
                dx = X[yi, xi] - cx
                dy = Y[yi, xi] - cy
                dist = np.sqrt(dx**2 + dy**2)
                if dist < radius:
                    # Gaussian hill
                    dem[yi, xi] += height * np.exp(-((dist/radius) ** 2) * 3)
    
    # Thêm một số thung lũng nhỏ
    for i in range(3):
        start_x = np.random.uniform(0, 0.3)
        start_y = np.random.uniform(0, 1)
        for yi in range(size):
            for xi in range(size):
                valley_x = start_x + X[yi, xi] * 0.3
                valley_y = start_y
                dx = X[yi, xi] - valley_x
                dy = Y[yi, xi] - valley_y
                dist = np.abs(dy)
                if dist < 0.1:
                    dem[yi, xi] -= (1 - dist/0.1) * 15
    
    # Thêm biến động địa hình phức tạp
    dem += np.random.randn(size, size) * 2
    
    print(f"   ✅ Độ cao min: {np.min(dem):.2f}m")
    print(f"   ✅ Độ cao max: {np.max(dem):.2f}m")
    print(f"   ✅ Độ cao TB: {np.mean(dem):.2f}m")
    
    return dem

def create_realistic_dem_mekong_delta(size=100):
    """
    Tạo DEM cho đồng bằng sông Cửu Long (rất hay ngập)
    - Độ cao: 0-3m (rất thấp)
    - Rất bằng phẳng
    - Nhiều kênh rạch
    """
    print("🗺️  Tạo DEM mô phỏng Đồng bằng sông Cửu Long...")
    
    x = np.linspace(0, 1, size)
    y = np.linspace(0, 1, size)
    X, Y = np.meshgrid(x, y)
    
    # Độ cao rất thấp và bằng phẳng
    dem = 1.5 + 0.5 * np.sin(X * np.pi) * np.cos(Y * np.pi)
    
    # Thêm các kênh rạch (vùng thấp hơn)
    for i in range(5):
        angle = np.random.uniform(0, np.pi)
        offset = np.random.uniform(-0.3, 0.3)
        
        rotated_y = Y * np.cos(angle) + X * np.sin(angle)
        channel_distance = np.abs(rotated_y - 0.5 - offset)
        channel_effect = np.exp(-channel_distance * 30) * 1.2
        dem -= channel_effect
    
    # Một số vùng cao hơn một chút (bờ bao)
    np.random.seed(456)
    for i in range(4):
        cx, cy = np.random.uniform(0.2, 0.8, 2)
        radius = np.random.uniform(0.08, 0.12)
        height = np.random.uniform(0.5, 1.0)
        
        for yi in range(size):
            for xi in range(size):
                dx = X[yi, xi] - cx
                dy = Y[yi, xi] - cy
                dist = np.sqrt(dx**2 + dy**2)
                if dist < radius:
                    dem[yi, xi] += (1 - dist/radius) * height
    
    # Micro-topography
    dem += np.random.randn(size, size) * 0.1
    
    # Đảm bảo không âm
    dem = np.maximum(dem, 0.2)
    
    print(f"   ✅ Độ cao min: {np.min(dem):.2f}m")
    print(f"   ✅ Độ cao max: {np.max(dem):.2f}m")
    print(f"   ✅ Độ cao TB: {np.mean(dem):.2f}m")
    
    return dem

def create_realistic_dem_hanoi(size=100):
    """
    Tạo DEM cho Hà Nội (vùng thấp gần sông Hồng)
    - Độ cao: 5-15m
    - Có đê sông Hồng (vùng cao hơn)
    - Nhiều khu vực trũng
    """
    print("🗺️  Tạo DEM mô phỏng Hà Nội...")
    
    x = np.linspace(0, 1, size)
    y = np.linspace(0, 1, size)
    X, Y = np.meshgrid(x, y)
    
    # Base elevation
    dem = 10 + 3 * np.sin(X * 1.5 * np.pi) * np.cos(Y * 1.5 * np.pi)
    
    # Sông Hồng (chạy xiên qua)
    river_y = 0.4 + (X - 0.5) * 0.3
    river_distance = np.abs(Y - river_y)
    river_effect = np.exp(-river_distance * 15) * 4
    dem -= river_effect
    
    # Đê sông Hồng (2 bên sông cao hơn)
    dike_distance = np.abs(river_distance - 0.05)
    dike_effect = np.exp(-dike_distance * 50) * 3
    dem += dike_effect
    
    # Khu vực nội thành (một số chỗ cao hơn)
    center_region = np.exp(-((X - 0.5)**2 + (Y - 0.6)**2) * 10)
    dem += center_region * 2
    
    # Vùng trũng (hay ngập)
    np.random.seed(789)
    for i in range(6):
        cx, cy = np.random.uniform(0.2, 0.8, 2)
        if np.abs(cy - river_y[int(cx * (size-1)), 0]) < 0.15:
            continue  # Không tạo ở quá gần sông
        radius = np.random.uniform(0.08, 0.15)
        depth = np.random.uniform(1.5, 3.0)
        
        for yi in range(size):
            for xi in range(size):
                dx = X[yi, xi] - cx
                dy = Y[yi, xi] - cy
                dist = np.sqrt(dx**2 + dy**2)
                if dist < radius:
                    dem[yi, xi] -= (1 - dist/radius) * depth
    
    dem += np.random.randn(size, size) * 0.3
    dem = np.maximum(dem, 3.0)
    
    print(f"   ✅ Độ cao min: {np.min(dem):.2f}m")
    print(f"   ✅ Độ cao max: {np.max(dem):.2f}m")
    print(f"   ✅ Độ cao TB: {np.mean(dem):.2f}m")
    
    return dem

def save_dem_data(dem, region_name, metadata):
    """Lưu DEM và metadata"""
    data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
    os.makedirs(data_dir, exist_ok=True)
    
    # Lưu DEM
    dem_path = os.path.join(data_dir, f'{region_name}_dem.npy')
    np.save(dem_path, dem)
    print(f"✅ Đã lưu DEM: {dem_path}")
    
    # Lưu metadata
    metadata_path = os.path.join(data_dir, f'{region_name}_metadata.json')
    with open(metadata_path, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    print(f"✅ Đã lưu metadata: {metadata_path}")
    
    print(f"   - Kích thước: {dem.shape}")
    print(f"   - Độ cao min: {np.min(dem):.2f}m")
    print(f"   - Độ cao max: {np.max(dem):.2f}m")
    print(f"   - Độ cao trung bình: {np.mean(dem):.2f}m")
    print()

def main():
    """Tạo dữ liệu DEM mô phỏng thực tế cho các khu vực Việt Nam"""
    print("=" * 70)
    print("🗺️  TẠO DỮ LIỆU DEM MÔ PHỎNG THỰC TẾ - VIỆT NAM")
    print("=" * 70)
    print()
    
    # 1. TPHCM - Khu vực hay ngập lụt
    print("1️⃣  Khu vực: TP. HỒ CHÍ MINH (Quận trung tâm)")
    print("-" * 70)
    hcmc_dem = create_realistic_dem_hcmc(size=100)
    hcmc_metadata = {
        "name": "TP. Hồ Chí Minh (Trung tâm)",
        "description": "Khu vực trung tâm TPHCM, gần sông Sài Gòn. Độ cao thấp, nhiều khu vực trũng, thường xuyên ngập úng trong mùa mưa.",
        "cell_size": 30.0,
        "location": {
            "lat": 10.7769,
            "lon": 106.7009,
            "name": "Quận 1, TPHCM",
            "region": "Đông Nam Bộ"
        },
        "characteristics": {
            "terrain": "Đồng bằng ven sông",
            "elevation_range": "0.5-10m",
            "drainage": "Kém",
            "flood_frequency": "Cao (5-8 lần/năm)",
            "soil_type": "Phù sa",
            "land_use": "Đô thị đông dân"
        },
        "flood_risk": {
            "level": "Cao",
            "main_causes": [
                "Triều cường",
                "Mưa lớn",
                "Thoát nước kém",
                "Nền đất thấp"
            ],
            "affected_areas": [
                "Quận 1",
                "Quận 3",
                "Quận 4",
                "Quận 5"
            ]
        }
    }
    save_dem_data(hcmc_dem, 'tphcm_real', hcmc_metadata)
    
    # 2. Đồng bằng sông Cửu Long - Rất hay ngập
    print("2️⃣  Khu vực: ĐỒNG BẰNG SÔNG CỬU LONG")
    print("-" * 70)
    mekong_dem = create_realistic_dem_mekong_delta(size=100)
    mekong_metadata = {
        "name": "Đồng bằng sông Cửu Long",
        "description": "Vùng đồng bằng thấp, nhiều kênh rạch, ngập lụt thường xuyên theo mùa nước nổi.",
        "cell_size": 30.0,
        "location": {
            "lat": 10.2500,
            "lon": 105.9667,
            "name": "Cần Thơ/An Giang",
            "region": "Đồng bằng sông Cửu Long"
        },
        "characteristics": {
            "terrain": "Đồng bằng rất thấp",
            "elevation_range": "0.2-3m",
            "drainage": "Rất kém",
            "flood_frequency": "Rất cao (mùa nước nổi)",
            "soil_type": "Phù sa sông Cửu Long",
            "land_use": "Nông nghiệp, nuôi trồng thủy sản"
        },
        "flood_risk": {
            "level": "Rất cao",
            "main_causes": [
                "Nước lũ từ thượng nguồn",
                "Triều cường",
                "Địa hình thấp",
                "Hệ thống kênh rạch"
            ]
        }
    }
    save_dem_data(mekong_dem, 'mekong_real', mekong_metadata)
    
    # 3. Hà Nội - Hay ngập
    print("3️⃣  Khu vực: HÀ NỘI (Gần sông Hồng)")
    print("-" * 70)
    hanoi_dem = create_realistic_dem_hanoi(size=100)
    hanoi_metadata = {
        "name": "Hà Nội (Vùng trũng)",
        "description": "Khu vực nội thành Hà Nội, gần sông Hồng. Một số khu vực trũng hay bị ngập trong mùa mưa bão.",
        "cell_size": 30.0,
        "location": {
            "lat": 21.0285,
            "lon": 105.8542,
            "name": "Hoàn Kiếm, Hà Nội",
            "region": "Đồng bằng Bắc Bộ"
        },
        "characteristics": {
            "terrain": "Đồng bằng ven sông",
            "elevation_range": "3-15m",
            "drainage": "Trung bình",
            "flood_frequency": "Trung bình (2-4 lần/năm)",
            "soil_type": "Phù sa sông Hồng",
            "land_use": "Đô thị"
        },
        "flood_risk": {
            "level": "Trung bình đến Cao",
            "main_causes": [
                "Mưa lớn cục bộ",
                "Thoát nước đô thị kém",
                "Một số khu vực trũng"
            ]
        }
    }
    save_dem_data(hanoi_dem, 'hanoi_real', hanoi_metadata)
    
    # 4. Đà Lạt - Ít ngập lụt
    print("4️⃣  Khu vực: ĐÀ LẠT (Cao nguyên)")
    print("-" * 70)
    dalat_dem = create_realistic_dem_dalat(size=100)
    dalat_metadata = {
        "name": "Đà Lạt (Cao nguyên)",
        "description": "Khu vực cao nguyên Lâm Viên, độ cao 1400-1600m. Địa hình dốc, thoát nước tốt, hiếm khi ngập lụt.",
        "cell_size": 30.0,
        "location": {
            "lat": 11.9404,
            "lon": 108.4583,
            "name": "Đà Lạt, Lâm Đồng",
            "region": "Tây Nguyên"
        },
        "characteristics": {
            "terrain": "Cao nguyên, đồi núi",
            "elevation_range": "1400-1600m",
            "drainage": "Rất tốt",
            "flood_frequency": "Rất thấp",
            "soil_type": "Đất đỏ bazan",
            "land_use": "Nông nghiệp, du lịch"
        },
        "flood_risk": {
            "level": "Rất thấp",
            "main_causes": [
                "Hiếm khi xảy ra ngập",
                "Chỉ có thể ngập cục bộ tại thung lũng"
            ]
        }
    }
    save_dem_data(dalat_dem, 'dalat_real', dalat_metadata)
    
    print("=" * 70)
    print("✨ HOÀN THÀNH!")
    print("=" * 70)
    print()
    print("📊 Đã tạo 4 khu vực DEM mô phỏng thực tế:")
    print("   1. TP. Hồ Chí Minh (0.5-10m) - Hay ngập")
    print("   2. Đồng bằng sông Cửu Long (0.2-3m) - Rất hay ngập")
    print("   3. Hà Nội (3-15m) - Trung bình")
    print("   4. Đà Lạt (1400-1600m) - Ít ngập")
    print()
    print("🌐 Các file đã được lưu trong thư mục 'data/'")
    print("   - Khởi động lại web server để xem các khu vực mới")
    print("   - cd backend && python3 app.py")
    print()
    print("💡 Lưu ý:")
    print("   - Đây là dữ liệu MÔ PHỎNG dựa trên đặc điểm thực tế")
    print("   - Để có DEM THỰC, xem DATA_DOWNLOAD_GUIDE.md")
    print()

if __name__ == '__main__':
    main()
