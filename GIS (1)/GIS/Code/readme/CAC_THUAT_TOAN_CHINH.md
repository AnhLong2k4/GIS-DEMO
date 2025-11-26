# 🧠 CÁC THUẬT TOÁN CHÍNH TRONG GIS_ALGORITHMS.PY

---

## **📊 TỔNG QUAN 6 THUẬT TOÁN**

```
FloodRiskAnalyzer
    │
    ├─► 1. calculate_slope()              [Horn Algorithm]
    ├─► 2. classify_elevation_risk()       [Percentile Classification]
    ├─► 3. model_water_accumulation()      [Physical Model]
    ├─► 4. calculate_flood_risk()          [Overlay Analysis]
    ├─► 5. _calculate_statistics()         [Zonal Statistics]
    └─► 6. get_point_info()                [Spatial Query]
```

---

## **1️⃣ THUẬT TOÁN HORN (1981) - TÍNH ĐỘ DỐC**

### **📐 Mục đích:**
Tính độ dốc địa hình từ DEM để xác định khả năng thoát nước.

### **🔬 Nguyên lý:**
Sử dụng **Convolution với Kernel 3×3** để tính đạo hàm bậc nhất của bề mặt.

### **💻 Công thức toán học:**

```python
# Kernel Sobel mở rộng (Horn's method)
Gx = [[-1,  0,  1],      # Gradient theo X (hướng Đông-Tây)
      [-2,  0,  2], 
      [-1,  0,  1]] / (8 × cell_size)

Gy = [[ 1,  2,  1],      # Gradient theo Y (hướng Bắc-Nam)
      [ 0,  0,  0], 
      [-1, -2, -1]] / (8 × cell_size)

# Tích chập (Convolution)
∂z/∂x = DEM ⊗ Gx
∂z/∂y = DEM ⊗ Gy

# Tính độ dốc
slope = arctan(√((∂z/∂x)² + (∂z/∂y)²)) × 180/π
```

### **📝 Ví dụ:**
```
DEM (3×3):        Gx result:      Gy result:
[10  10  10]      [ 0   0   0]    [-0.67 -0.67 -0.67]
[10   5  10]  →   [-2.5 -5 -2.5]  [ 0     0     0   ]
[10  10  10]      [ 0   0   0]    [ 0.67  0.67  0.67]

slope tại center = arctan(√(25 + 0)) = arctan(5) ≈ 78.7°
```

### **✅ Ưu điểm:**
- Trung bình có trọng số → giảm nhiễu
- Tính toán nhanh với scipy.ndimage.convolve
- Chuẩn công nghiệp (dùng trong ArcGIS, QGIS)

---

## **2️⃣ PERCENTILE CLASSIFICATION - PHÂN LOẠI ĐỘ CAO**

### **📊 Mục đích:**
Phân chia DEM thành 5 cấp độ rủi ro dựa trên phân phối độ cao.

### **🔬 Nguyên lý:**
Sử dụng **Quantile/Percentile** để chia đều dữ liệu thành các nhóm.

### **💻 Thuật toán:**

```python
# Bước 1: Tính percentiles
P = [0%, 20%, 40%, 60%, 80%, 100%]
Thresholds = [min, P20, P40, P60, P80, max]

# Ví dụ với DEM có độ cao 0-50m:
Thresholds = [0, 10, 20, 30, 40, 50]

# Bước 2: Phân loại ĐẢO NGƯỢC
if elevation ∈ [0, 10):    risk = 5 (Rất cao)   ← Thấp nhất
if elevation ∈ [10, 20):   risk = 4 (Cao)
if elevation ∈ [20, 30):   risk = 3 (Trung bình)
if elevation ∈ [30, 40):   risk = 2 (Thấp)
if elevation ∈ [40, 50]:   risk = 1 (Rất thấp) ← Cao nhất
```

### **📈 Ví dụ thực tế:**
```
TP.HCM (DEM 0-10m):
Percentiles = [0.5, 2.1, 4.2, 6.5, 8.9, 10.0]

Vùng < 2.1m (20% thấp nhất) → Risk = 5 → Quận 1, 3, 4
Vùng > 8.9m (20% cao nhất) → Risk = 1 → Thủ Đức, Bình Thạnh
```

### **✅ Ưu điểm:**
- Tự động thích nghi với từng khu vực
- Phân bố đều các class (mỗi class ~20% diện tích)
- Không cần ngưỡng cố định

---

## **3️⃣ PHYSICAL WATER ACCUMULATION MODEL - MÔ HÌNH TÍCH NƯỚC**

### **💧 Mục đích:**
Mô phỏng độ sâu nước tích tụ sau mưa dựa trên địa hình và thoát nước.

### **🔬 Nguyên lý:**
Kết hợp **Conservation of Mass** và **Runoff Coefficient**.

### **💻 Công thức vật lý:**

```python
# Input
R = Rainfall (mm)
S = Slope (degree)
D = Drainage factor (0.5-2.0)

# Processing
R_cm = R / 10                           # mm → cm
S_norm = clip(S / 45°, 0, 0.9)         # Normalize slope [0-0.9]
Runoff = 1 - S_norm                    # Runoff coefficient

# Output
Water_depth = (R_cm × Runoff) / D
```

### **📐 Giải thích các thành phần:**

#### **A. Slope Factor (S_norm):**
```
Slope 0°   → S_norm = 0    → Runoff = 1.0  → Giữ 100% nước
Slope 22.5° → S_norm = 0.5  → Runoff = 0.5  → Giữ 50% nước
Slope 45°   → S_norm = 0.9  → Runoff = 0.1  → Giữ 10% nước
```

#### **B. Drainage Factor (D):**
```
D = 0.5  → Thoát nước KÉM   → Nước tích gấp đôi
D = 1.0  → Thoát nước BÌNH THƯỜNG
D = 2.0  → Thoát nước TỐT   → Nước tích giảm một nửa
```

### **📊 Ví dụ tính toán:**

**Case 1: Vùng trũng**
```
Mưa = 100mm, Slope = 2°, Drainage = 0.8 (kém)

S_norm = 2/45 = 0.044
Runoff = 1 - 0.044 = 0.956
Water = (10 × 0.956) / 0.8 = 11.95 cm ✓ Ngập sâu
```

**Case 2: Vùng dốc**
```
Mưa = 100mm, Slope = 20°, Drainage = 1.5 (tốt)

S_norm = 20/45 = 0.444
Runoff = 1 - 0.444 = 0.556
Water = (10 × 0.556) / 1.5 = 3.71 cm ✓ Ngập ít
```

### **✅ Ưu điểm:**
- Đơn giản, nhanh
- Phản ánh đúng vật lý
- Tham số dễ điều chỉnh

---

## **4️⃣ WEIGHTED OVERLAY ANALYSIS - TỔNG HỢP RỦI RO**

### **🎯 Mục đích:**
Kết hợp nhiều lớp dữ liệu thành 1 bản đồ rủi ro tổng hợp.

### **🔬 Nguyên lý:**
**Multi-Criteria Decision Analysis (MCDA)** với trọng số.

### **💻 Thuật toán:**

```python
# Bước 1: NORMALIZE tất cả về [0-1]
E_norm = elevation_risk / 5.0           # [1-5] → [0.2-1.0]
S_norm = 1 - clip(slope / 45°, 0, 1)   # [0-45°] → [1.0-0.0]
W_norm = clip(water_depth / 50cm, 0, 1) # [0-∞] → [0-1.0]

# Bước 2: WEIGHTED SUM
Risk_total = w₁×E + w₂×S + w₃×W
           = 0.3×E_norm + 0.2×S_norm + 0.5×W_norm

# Bước 3: RECLASSIFY thành 5 classes
if Risk < 0.2:          Class 1 (Rất thấp)
if 0.2 ≤ Risk < 0.4:    Class 2 (Thấp)
if 0.4 ≤ Risk < 0.6:    Class 3 (Trung bình)
if 0.6 ≤ Risk < 0.8:    Class 4 (Cao)
if Risk ≥ 0.8:          Class 5 (Rất cao)
```

### **⚖️ Giải thích trọng số:**

```
┌─────────────────────────────────────┐
│ TRỌNG SỐ                            │
├─────────────────────────────────────┤
│ Water depth:    50% (quan trọng nhất)│ ← Thực tế ngập
│ Elevation:      30%                  │ ← Địa hình tổng thể
│ Slope:          20%                  │ ← Thoát nước tự nhiên
└─────────────────────────────────────┘
```

### **📈 Ví dụ:**

**Điểm A: Vùng nguy hiểm**
```
E_norm = 0.8 (độ cao thấp)
S_norm = 0.9 (độ dốc 4.5°)
W_norm = 0.95 (nước 47.5cm)

Risk = 0.3×0.8 + 0.2×0.9 + 0.5×0.95
     = 0.24 + 0.18 + 0.475
     = 0.895 → Class 5 (Rất cao) ✓
```

**Điểm B: Vùng an toàn**
```
E_norm = 0.2 (độ cao cao)
S_norm = 0.1 (độ dốc 40°)
W_norm = 0.05 (nước 2.5cm)

Risk = 0.3×0.2 + 0.2×0.1 + 0.5×0.05
     = 0.06 + 0.02 + 0.025
     = 0.105 → Class 1 (Rất thấp) ✓
```

### **✅ Ưu điểm:**
- Kết hợp nhiều yếu tố
- Trọng số có thể điều chỉnh theo địa phương
- Kết quả trực quan, dễ hiểu

---

## **5️⃣ ZONAL STATISTICS - THỐNG KÊ VÙNG**

### **📊 Mục đích:**
Tính toán diện tích, tỷ lệ, giá trị trung bình cho từng cấp độ rủi ro.

### **💻 Thuật toán:**

```python
for each risk_class in [1, 2, 3, 4, 5]:
    # Đếm số ô
    count = sum(risk_classes == class)
    
    # Tính diện tích
    area_km² = (count × cell_size²) / 1,000,000
    
    # Tính tỷ lệ %
    percentage = (count / total_cells) × 100
    
    # Độ sâu nước trung bình trong vùng
    avg_water = mean(water_depth[risk_classes == class])
```

### **📋 Output:**
```json
{
  "total_area_km2": 9.0,
  "risk_distribution": {
    "Rất cao": {
      "count": 2000,
      "area_km2": 1.8,
      "percentage": 20.0,
      "avg_water_depth_cm": 35.2
    },
    "Cao": {...},
    ...
  }
}
```

### **✅ Ứng dụng:**
- Báo cáo tổng quan
- So sánh giữa các khu vực
- Ưu tiên đầu tư hạ tầng

---

## **6️⃣ SPATIAL QUERY - TRUY VẤN ĐIỂM**

### **🎯 Mục đích:**
Lấy thông tin chi tiết tại một tọa độ cụ thể (Click trên bản đồ).

### **💻 Thuật toán:**

```python
# Input: (x, y, rainfall, drainage)
# Output: Thông tin tại điểm

1. Kiểm tra tọa độ hợp lệ:
   if x < 0 or x ≥ width or y < 0 or y ≥ height:
       return error

2. Chạy phân tích toàn bộ:
   result = calculate_flood_risk(rainfall, drainage)

3. Extract giá trị tại [y, x]:
   elevation = dem[y, x]
   slope = result['slope'][y, x]
   water = result['water_depth'][y, x]
   risk_class = result['risk_classes'][y, x]

4. Format response:
   return {
       'elevation_m': 5.2,
       'slope_deg': 3.5,
       'water_depth_cm': 28.3,
       'risk_level': 'Cao'
   }
```

### **🖱️ Use case:**
```
User click tại (50, 50) trên bản đồ TPHCM:
→ Backend chạy get_point_info(50, 50, 100, 1.0)
→ Trả về: "Độ cao 3.2m, Độ dốc 2°, Ngập 32cm, Rủi ro CAO"
```

---

## **📚 TÓM TẮT SO SÁNH CÁC THUẬT TOÁN**

| **Thuật toán** | **Input** | **Output** | **Độ phức tạp** | **Công nghệ** |
|----------------|-----------|------------|-----------------|---------------|
| **Horn (Slope)** | DEM | Ma trận độ dốc | O(n×m) | Convolution |
| **Percentile** | DEM | Ma trận risk classes | O(n×m log(n×m)) | Quantile sort |
| **Water Model** | Rainfall, Slope, Drainage | Ma trận độ sâu nước | O(n×m) | Arithmetic |
| **Overlay** | Elevation, Slope, Water | Ma trận risk tổng hợp | O(n×m) | Weighted sum |
| **Statistics** | Risk classes, Water depth | Dictionary stats | O(5×n×m) | Loop + aggregate |
| **Point Query** | x, y, params | Point info dict | O(1) | Array indexing |

---

## **🎓 KẾT LUẬN CHO GIẢNG VIÊN**

**"Em xin trình bày 6 thuật toán chính:**

1. **Horn (1981)** - Tính độ dốc bằng convolution kernel 3×3
2. **Percentile Classification** - Phân loại rủi ro theo độ cao
3. **Physical Water Model** - Mô hình tích nước dựa trên mưa và địa hình
4. **Weighted Overlay** - Tổng hợp rủi ro với trọng số 30-20-50
5. **Zonal Statistics** - Thống kê diện tích từng cấp độ rủi ro
6. **Spatial Query** - Truy vấn thông tin điểm theo tọa độ

**Tất cả thuật toán đều:**
- ✅ Có cơ sở khoa học rõ ràng
- ✅ Hiệu năng cao (vectorized với NumPy)
- ✅ Áp dụng trong GIS thực tế (ArcGIS, QGIS)
- ✅ Dễ kiểm chứng và điều chỉnh"

---

## **📖 TÀI LIỆU THAM KHẢO**

1. **Horn, B.K.P. (1981)**. "Hill shading and the reflectance map". Proceedings of the IEEE, 69(1), 14-47.
2. **Burrough, P.A. & McDonnell, R.A. (1998)**. "Principles of Geographical Information Systems". Oxford University Press.
3. **ESRI (2023)**. "How Slope works". ArcGIS Pro Documentation.
4. **Malczewski, J. (1999)**. "GIS and Multicriteria Decision Analysis". John Wiley & Sons.
5. **Zevenbergen, L.W. & Thorne, C.R. (1987)**. "Quantitative analysis of land surface topography". Earth Surface Processes and Landforms, 12(1), 47-56.

---

**Tài liệu được tạo bởi: GitHub Copilot**  
**Ngày: 05/11/2025**  
**Dự án: Hệ thống Đánh giá Rủi ro Ngập lụt - GIS Project**  
**File: backend/gis_algorithms.py**
