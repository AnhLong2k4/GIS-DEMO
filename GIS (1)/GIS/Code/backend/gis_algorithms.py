"""
Thuật toán GIS cho phân tích rủi ro ngập lụt
Bao gồm: Surface Analysis, Slope Calculation, Overlay Analysis, Flood Risk Modeling
"""

import numpy as np
from scipy.ndimage import convolve
from typing import Tuple, Dict

class FloodRiskAnalyzer:
    """
    Class chính để phân tích rủi ro ngập lụt dựa trên:
    - DEM (Digital Elevation Model)
    - Lượng mưa
    - Khả năng thoát nước
    """
    
    def __init__(self, dem: np.ndarray, cell_size: float = 30.0):
        """
        Khởi tạo analyzer với DEM data
        
        Args:
            dem: Ma trận độ cao (Digital Elevation Model)
            cell_size: Kích thước mỗi ô lưới (mét)
        """
        self.dem = dem
        self.cell_size = cell_size
        self.height, self.width = dem.shape
    
    def calculate_slope(self) -> np.ndarray:
        """
        THUẬT TOÁN 1: TÍNH ĐỘ DỐC (HORN ALGORITHM, 1981)
        
        Tính toán độ dốc (Slope) từ DEM sử dụng thuật toán Horn (1981)
        - Phương pháp: Convolution với kernel 3x3
        - Mục đích: Xác định khả năng thoát nước tự nhiên
        
        Returns:
            Ma trận độ dốc (độ)
        """
        # Kernel để tính đạo hàm theo x và y
        kernel_x = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]]) / (8 * self.cell_size)
        kernel_y = np.array([[1, 2, 1], [0, 0, 0], [-1, -2, -1]]) / (8 * self.cell_size)
        
        # Tính gradient theo x và y
        dzdx = convolve(self.dem, kernel_x, mode='constant', cval=0.0)
        dzdy = convolve(self.dem, kernel_y, mode='constant', cval=0.0)
        
        # Tính độ dốc (độ)
        slope_rad = np.arctan(np.sqrt(dzdx**2 + dzdy**2))
        slope_deg = np.degrees(slope_rad)
        
        return slope_deg
    
    def classify_elevation_risk(self, num_classes: int = 5) -> np.ndarray:
        """
        THUẬT TOÁN 2: PHÂN LOẠI RỦI RO THEO ĐỘ CAO (PERCENTILE CLASSIFICATION)
        
        Phân loại rủi ro dựa trên độ cao (Reclassification)
        - Phương pháp: Percentile-based classification
        - Nguyên tắc: Độ cao thấp = Rủi ro cao
        
        Args:
            num_classes: Số lớp phân loại (mặc định 5)
        
        Returns:
            Ma trận rủi ro độ cao (1=thấp nhất, 5=cao nhất)
        """
        # Tính percentile để phân loại
        percentiles = np.linspace(0, 100, num_classes + 1)
        thresholds = np.percentile(self.dem, percentiles)
        
        # Phân loại: độ thấp = rủi ro cao
        elevation_risk = np.zeros_like(self.dem)
        for i in range(num_classes):
            mask = (self.dem >= thresholds[i]) & (self.dem < thresholds[i + 1])
            elevation_risk[mask] = num_classes - i  # Đảo ngược: thấp = rủi ro cao
        
        return elevation_risk
    
    def model_water_accumulation(self, rainfall_mm: float, drainage_factor: float = 1.0) -> np.ndarray:
        """
        THUẬT TOÁN 3: MÔ HÌNH TÍCH NƯỚC (PHYSICAL WATER MODEL)
        
        Mô hình hóa tích nước dựa trên lượng mưa và khả năng thoát nước
        - Phương pháp: Conservation of Mass + Runoff Coefficient
        - Công thức: Water_depth = (Rainfall × Runoff) / Drainage
        
        Args:
            rainfall_mm: Lượng mưa (mm)
            drainage_factor: Hệ số thoát nước (0.5=kém, 1.0=trung bình, 2.0=tốt)
        
        Returns:
            Ma trận mức nước tích tụ ước tính (cm)
        """
        # Chuyển đổi mm sang cm
        rainfall_cm = rainfall_mm / 10.0
        
        # Tính độ dốc
        slope = self.calculate_slope()
        
        # Vùng trũng (độ dốc thấp) giữ nước nhiều hơn
        # Công thức: water_depth = rainfall * (1 - slope_factor) / drainage_factor
        slope_factor = np.clip(slope / 45.0, 0, 0.9)  # Normalize slope, max 90%
        
        water_accumulation = rainfall_cm * (1 - slope_factor) / drainage_factor
        
        return water_accumulation
    
    def calculate_flood_risk(self, rainfall_mm: float, drainage_factor: float = 1.0) -> Dict:
        """
        THUẬT TOÁN 4: TỔNG HỢP RỦI RO (WEIGHTED OVERLAY ANALYSIS)
        
        Tính toán rủi ro ngập lụt tổng hợp (Overlay Analysis)
        - Phương pháp: Multi-Criteria Decision Analysis (MCDA)
        - Kết hợp: Độ cao (30%) + Độ dốc (20%) + Tích nước (50%)
        - Output: Risk score [0-1] → Phân loại 5 cấp độ
        
        Args:
            rainfall_mm: Lượng mưa (mm)
            drainage_factor: Hệ số thoát nước
        
        Returns:
            Dictionary chứa các lớp phân tích
        """
        # 1. Phân tích độ cao
        elevation_risk = self.classify_elevation_risk(num_classes=5)
        
        # 2. Tính độ dốc
        slope = self.calculate_slope()
        
        # 3. Mô hình tích nước
        water_depth = self.model_water_accumulation(rainfall_mm, drainage_factor)
        
        # 4. Tính rủi ro tổng hợp (Overlay)
        # Normalize các yếu tố về scale 0-1
        norm_elevation_risk = elevation_risk / 5.0
        norm_slope_risk = 1 - np.clip(slope / 45.0, 0, 1)  # Slope thấp = rủi ro cao
        norm_water_depth = np.clip(water_depth / 50.0, 0, 1)  # Max 50cm
        
        # Trọng số cho từng yếu tố
        w_elevation = 0.3
        w_slope = 0.2
        w_water = 0.5
        
        # Tính risk score tổng hợp
        total_risk = (w_elevation * norm_elevation_risk + 
                     w_slope * norm_slope_risk + 
                     w_water * norm_water_depth)
        
        # Phân loại rủi ro: 1-5 (Thấp đến Cao)
        risk_classes = np.zeros_like(total_risk)
        risk_classes[total_risk < 0.2] = 1  # Rất thấp
        risk_classes[(total_risk >= 0.2) & (total_risk < 0.4)] = 2  # Thấp
        risk_classes[(total_risk >= 0.4) & (total_risk < 0.6)] = 3  # Trung bình
        risk_classes[(total_risk >= 0.6) & (total_risk < 0.8)] = 4  # Cao
        risk_classes[total_risk >= 0.8] = 5  # Rất cao
        
        return {
            'elevation_risk': elevation_risk,
            'slope': slope,
            'water_depth': water_depth,
            'total_risk_score': total_risk,
            'risk_classes': risk_classes,
            'statistics': self._calculate_statistics(risk_classes, water_depth)
        }
    
    def _calculate_statistics(self, risk_classes: np.ndarray, water_depth: np.ndarray) -> Dict:
        """
        THUẬT TOÁN 5: THỐNG KÊ VÙNG (ZONAL STATISTICS)
        
        Tính thống kê diện tích, tỷ lệ, giá trị TB cho từng cấp độ rủi ro
        - Mục đích: Báo cáo tổng quan, so sánh khu vực
        """
        total_cells = risk_classes.size
        
        stats = {
            'total_area_km2': (total_cells * self.cell_size * self.cell_size) / 1_000_000,
            'risk_distribution': {}
        }
        
        risk_levels = ['Rất thấp', 'Thấp', 'Trung bình', 'Cao', 'Rất cao']
        for i, level in enumerate(risk_levels, 1):
            count = np.sum(risk_classes == i)
            area_km2 = (count * self.cell_size * self.cell_size) / 1_000_000
            percentage = (count / total_cells) * 100
            avg_water = np.mean(water_depth[risk_classes == i]) if count > 0 else 0
            
            stats['risk_distribution'][level] = {
                'count': int(count),
                'area_km2': round(area_km2, 3),
                'percentage': round(percentage, 2),
                'avg_water_depth_cm': round(avg_water, 2)
            }
        
        return stats
    
    def get_point_info(self, x: int, y: int, rainfall_mm: float, drainage_factor: float) -> Dict:
        """
        THUẬT TOÁN 6: TRUY VẤN ĐIỂM (SPATIAL QUERY)
        
        Truy vấn thông tin tại một điểm cụ thể (Identify/Locate)
        - Mục đích: Lấy thông tin chi tiết khi user click vào bản đồ
        - Output: Elevation, Slope, Water depth, Risk level tại điểm
        
        Args:
            x, y: Tọa độ pixel
            rainfall_mm: Lượng mưa
            drainage_factor: Hệ số thoát nước
        
        Returns:
            Dictionary chứa thông tin chi tiết tại điểm
        """
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            return {'error': 'Tọa độ ngoài phạm vi'}
        
        # Tính toán các chỉ số
        result = self.calculate_flood_risk(rainfall_mm, drainage_factor)
        
        return {
            'coordinates': {'x': x, 'y': y},
            'elevation_m': float(self.dem[y, x]),
            'slope_deg': float(result['slope'][y, x]),
            'water_depth_cm': float(result['water_depth'][y, x]),
            'risk_score': float(result['total_risk_score'][y, x]),
            'risk_class': int(result['risk_classes'][y, x]),
            'risk_level': ['', 'Rất thấp', 'Thấp', 'Trung bình', 'Cao', 'Rất cao'][int(result['risk_classes'][y, x])]
        }
