"""
Flask Web Server cho hệ thống đánh giá rủi ro ngập lụt
"""

# Import các thư viện cần thiết
from flask import Flask, render_template, request, jsonify, send_from_directory  # Flask framework
from flask_cors import CORS  # Xử lý Cross-Origin Resource Sharing
import numpy as np  # Xử lý mảng số học và dữ liệu DEM
import json  # Xử lý dữ liệu JSON
import os  # Xử lý đường dẫn file và thư mục
from gis_algorithms import FloodRiskAnalyzer  # Module phân tích rủi ro ngập lụt

# Khởi tạo Flask app
# template_folder: thư mục chứa các file HTML
# static_folder: thư mục chứa CSS, JS, images
app = Flask(__name__, 
            template_folder='../frontend',
            static_folder='../static')

# Enable CORS để frontend có thể gọi API từ domain khác
CORS(app)

# Đường dẫn đến thư mục chứa dữ liệu DEM và metadata
DATA_DIR = os.path.join(os.path.dirname(__file__), '..', 'data')

def load_dem_data(region_name: str) -> np.ndarray:
    """
    Load DEM (Digital Elevation Model) data từ file .npy
    
    Args:
        region_name (str): Tên khu vực (vd: 'hanoi_real', 'tphcm_real')
        
    Returns:
        np.ndarray: Mảng 2D chứa dữ liệu độ cao địa hình
        
    Raises:
        FileNotFoundError: Nếu file DEM không tồn tại
    """
    # Tạo đường dẫn đến file DEM
    file_path = os.path.join(DATA_DIR, f'{region_name}_dem.npy')
    
    # Kiểm tra file có tồn tại không
    if os.path.exists(file_path):
        # Load và trả về dữ liệu DEM dạng numpy array
        return np.load(file_path)
    else:
        # Báo lỗi nếu không tìm thấy file
        raise FileNotFoundError(f"Không tìm thấy file DEM: {file_path}")

def load_region_metadata(region_name: str) -> dict:
    """
    Load metadata của khu vực từ file JSON
    
    Args:
        region_name (str): Tên khu vực
        
    Returns:
        dict: Dictionary chứa thông tin metadata (name, description, location, cell_size, etc.)
              Trả về {} nếu file không tồn tại
    """
    # Tạo đường dẫn đến file metadata
    file_path = os.path.join(DATA_DIR, f'{region_name}_metadata.json')
    
    # Kiểm tra file có tồn tại không
    if os.path.exists(file_path):
        # Đọc và parse file JSON với encoding UTF-8
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        # Trả về dictionary rỗng nếu không tìm thấy file
        return {}

@app.route('/')
def index():
    """
    Route cho trang chủ - Hiển thị bản đồ tương tác
    
    Returns:
        HTML: Render trang index_map.html
    """
    # Render template HTML cho giao diện bản đồ
    return render_template('index_map.html')

@app.route('/api/regions')
def get_regions():
    """
    API endpoint: Lấy danh sách các khu vực có sẵn
    
    Method: GET
    
    Returns:
        JSON: {
            'regions': [
                {
                    'id': 'region_name',
                    'name': 'Tên hiển thị',
                    'description': 'Mô tả khu vực',
                    'location': {'lat': ..., 'lng': ...}
                },
                ...
            ]
        }
    """
    regions = []
    
    # Tìm các file DEM trong thư mục data
    if os.path.exists(DATA_DIR):
        # Duyệt qua tất cả file trong thư mục data
        for filename in os.listdir(DATA_DIR):
            # Chỉ xử lý các file DEM (có đuôi _dem.npy)
            if filename.endswith('_dem.npy'):
                # Lấy tên khu vực từ tên file (bỏ phần _dem.npy)
                region_name = filename.replace('_dem.npy', '')
                
                # Load metadata của khu vực
                metadata = load_region_metadata(region_name)
                
                # Thêm thông tin khu vực vào danh sách
                regions.append({
                    'id': region_name,  # ID dùng để query
                    'name': metadata.get('name', region_name),  # Tên hiển thị
                    'description': metadata.get('description', ''),  # Mô tả
                    'location': metadata.get('location', {})  # Tọa độ địa lý
                })
    
    # Trả về danh sách regions dạng JSON
    return jsonify({'regions': regions})

@app.route('/api/analyze', methods=['POST'])
def analyze_flood_risk():
    """
    API endpoint: Phân tích rủi ro ngập lụt cho một khu vực
    
    Method: POST
    
    Request JSON:
    {
        "region": "region_name",  # Tên khu vực cần phân tích
        "rainfall": 100,          # Lượng mưa (mm)
        "drainage": 1.0           # Hệ số thoát nước (0.5=kém, 1.0=trung bình, 2.0=tốt)
    }
    
    Returns:
        JSON: Chứa đầy đủ dữ liệu phân tích (elevation, slope, water_depth, risk_classes, statistics)
    """
    try:
        # Lấy dữ liệu từ request
        data = request.get_json()
        region_name = data.get('region', 'flood_prone')  # Mặc định: flood_prone
        rainfall_mm = float(data.get('rainfall', 100))  # Mặc định: 100mm
        drainage_factor = float(data.get('drainage', 1.0))  # Mặc định: 1.0
        
        # Load DEM data của khu vực
        dem = load_dem_data(region_name)
        
        # Load metadata (chứa thông tin cell_size, tên khu vực, etc.)
        metadata = load_region_metadata(region_name)
        
        # Tạo FloodRiskAnalyzer với DEM và cell_size
        cell_size = metadata.get('cell_size', 30.0)  # Kích thước mỗi ô (m), mặc định 30m
        analyzer = FloodRiskAnalyzer(dem, cell_size=cell_size)
        
        # Thực hiện phân tích rủi ro ngập lụt
        result = analyzer.calculate_flood_risk(rainfall_mm, drainage_factor)
        
        # Chuẩn bị response data
        # Chuyển đổi numpy arrays sang list để có thể serialize JSON
        response = {
            'region': region_name,  # ID khu vực
            'region_name': metadata.get('name', region_name),  # Tên hiển thị
            'parameters': {
                'rainfall_mm': rainfall_mm,  # Lượng mưa đầu vào
                'drainage_factor': drainage_factor  # Hệ số thoát nước đầu vào
            },
            'dimensions': {
                'height': int(dem.shape[0]),  # Số hàng của DEM
                'width': int(dem.shape[1])  # Số cột của DEM
            },
            'elevation': {
                'min': float(np.min(dem)),  # Độ cao thấp nhất
                'max': float(np.max(dem)),  # Độ cao cao nhất
                'mean': float(np.mean(dem)),  # Độ cao trung bình
                'data': dem.tolist()  # Dữ liệu DEM đầy đủ
            },
            'slope': {
                'min': float(np.min(result['slope'])),  # Độ dốc nhỏ nhất
                'max': float(np.max(result['slope'])),  # Độ dốc lớn nhất
                'mean': float(np.mean(result['slope'])),  # Độ dốc trung bình
                'data': result['slope'].tolist()  # Dữ liệu độ dốc đầy đủ
            },
            'water_depth': {
                'min': float(np.min(result['water_depth'])),  # Độ sâu nước nhỏ nhất
                'max': float(np.max(result['water_depth'])),  # Độ sâu nước lớn nhất
                'mean': float(np.mean(result['water_depth'])),  # Độ sâu nước trung bình
                'data': result['water_depth'].tolist()  # Dữ liệu độ sâu nước đầy đủ
            },
            'risk_classes': {
                'data': result['risk_classes'].tolist()  # Phân loại rủi ro (0-4)
            },
            'statistics': result['statistics']  # Thống kê tổng hợp
        }
        
        # Trả về kết quả dạng JSON
        return jsonify(response)
    
    except Exception as e:
        # Xử lý lỗi và trả về thông báo lỗi
        return jsonify({'error': str(e)}), 500

@app.route('/api/point-info', methods=['POST'])
def get_point_info():
    """
    API endpoint: Lấy thông tin chi tiết tại một điểm cụ thể trên bản đồ
    
    Method: POST
    
    Request JSON:
    {
        "region": "region_name",  # Tên khu vực
        "x": 10,                  # Tọa độ x (cột) trong DEM
        "y": 20,                  # Tọa độ y (hàng) trong DEM
        "rainfall": 100,          # Lượng mưa (mm)
        "drainage": 1.0           # Hệ số thoát nước
    }
    
    Returns:
        JSON: Thông tin chi tiết tại điểm (elevation, slope, water_depth, risk_level, etc.)
    """
    try:
        # Lấy dữ liệu từ request
        data = request.get_json()
        region_name = data.get('region', 'flood_prone')
        x = int(data.get('x', 0))  # Tọa độ cột
        y = int(data.get('y', 0))  # Tọa độ hàng
        rainfall_mm = float(data.get('rainfall', 100))
        drainage_factor = float(data.get('drainage', 1.0))
        
        # Load DEM data của khu vực
        dem = load_dem_data(region_name)
        metadata = load_region_metadata(region_name)
        
        # Tạo FloodRiskAnalyzer
        cell_size = metadata.get('cell_size', 30.0)
        analyzer = FloodRiskAnalyzer(dem, cell_size=cell_size)
        
        # Lấy thông tin chi tiết tại điểm (x, y)
        # Trả về: elevation, slope, water_depth, risk_level, surrounding_info, etc.
        point_info = analyzer.get_point_info(x, y, rainfall_mm, drainage_factor)
        
        # Trả về thông tin dạng JSON
        return jsonify(point_info)
    
    except Exception as e:
        # Xử lý lỗi (vd: tọa độ ngoài phạm vi, file không tồn tại)
        return jsonify({'error': str(e)}), 500

@app.route('/api/compare', methods=['POST'])
def compare_regions():
    """
    API endpoint: So sánh rủi ro ngập lụt giữa 2 khu vực
    
    Method: POST
    
    Request JSON:
    {
        "region1": "flood_prone",  # Khu vực thứ nhất
        "region2": "low_flood",    # Khu vực thứ hai
        "rainfall": 100,           # Lượng mưa (mm) áp dụng cho cả 2 khu vực
        "drainage": 1.0            # Hệ số thoát nước áp dụng cho cả 2 khu vực
    }
    
    Returns:
        JSON: {
            'comparison': {
                'region1': {'name': '...', 'statistics': {...}},
                'region2': {'name': '...', 'statistics': {...}}
            },
            'parameters': {'rainfall_mm': ..., 'drainage_factor': ...}
        }
    """
    try:
        # Lấy dữ liệu từ request
        data = request.get_json()
        region1 = data.get('region1', 'flood_prone')  # Khu vực 1
        region2 = data.get('region2', 'low_flood')  # Khu vực 2
        rainfall_mm = float(data.get('rainfall', 100))
        drainage_factor = float(data.get('drainage', 1.0))
        
        # Dictionary lưu kết quả phân tích của cả 2 khu vực
        results = {}
        
        # Lặp qua cả 2 khu vực để phân tích
        for region_name in [region1, region2]:
            # Load DEM data
            dem = load_dem_data(region_name)
            metadata = load_region_metadata(region_name)
            
            # Tạo analyzer với cell_size từ metadata
            cell_size = metadata.get('cell_size', 30.0)
            analyzer = FloodRiskAnalyzer(dem, cell_size=cell_size)
            
            # Tính toán rủi ro ngập lụt
            result = analyzer.calculate_flood_risk(rainfall_mm, drainage_factor)
            
            # Lưu kết quả vào dictionary
            # Chỉ lưu statistics để so sánh, không lưu toàn bộ dữ liệu DEM
            results[region_name] = {
                'name': metadata.get('name', region_name),  # Tên hiển thị
                'statistics': result['statistics']  # Thống kê tổng hợp
            }
        
        # Trả về kết quả so sánh
        return jsonify({
            'comparison': results,  # Kết quả của cả 2 khu vực
            'parameters': {
                'rainfall_mm': rainfall_mm,  # Tham số lượng mưa
                'drainage_factor': drainage_factor  # Tham số thoát nước
            }
        })
    
    except Exception as e:
        # Xử lý lỗi (vd: khu vực không tồn tại, lỗi tính toán)
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    """
    Main entry point - Khởi chạy Flask server
    """
    # Đảm bảo thư mục data tồn tại
    # exist_ok=True: không báo lỗi nếu thư mục đã tồn tại
    os.makedirs(DATA_DIR, exist_ok=True)
    
    # In thông tin khởi động server
    print("=" * 60)
    print("🌊 HỆ THỐNG ĐÁNH GIÁ RỦI RO NGẬP LỤT")
    print("=" * 60)
    print(f"📂 Thư mục dữ liệu: {DATA_DIR}")
    print(f"🌐 Server đang chạy tại: http://localhost:5000")
    print("=" * 60)
    
    # Khởi chạy Flask development server
    # debug=True: Bật chế độ debug (tự động reload khi code thay đổi)
    # host='0.0.0.0': Cho phép truy cập từ các máy khác trong mạng
    # port=5000: Chạy trên cổng 5000
    app.run(debug=True, host='0.0.0.0', port=5000)
