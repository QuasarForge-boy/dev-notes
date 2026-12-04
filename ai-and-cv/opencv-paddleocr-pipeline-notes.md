# OpenCV + PaddleOCR 轻量图像特征提取与检索实战

> 适用场景：需要搭建一套部署简单、无需重型 GPU、就能从照片中自动提取“颜色 + 形状 + 关键文字”并支持多条件检索的轻量视觉系统（如校园失物招领、物品台账归档、小型物料管理等）。

---

## 1. 架构思路：传统视觉 + 轻量 OCR 的组合拳

面对日常物品拍照检索需求，直接上端到端多模态大模型或向量检索固然很强，但在校园/本地离线场景下往往成本过高、部署复杂。  
一个非常务实的轻量流水线如下：

```text
原始图片
  ├─► 预处理（尺寸归一化 + 去噪 + 主体区域粗定位）
  ├─► OpenCV 颜色分支（HSV 空间直方图 / 主色调映射 ──► 颜色标签）
  ├─► OpenCV 形状分支（轮廓提取 + 多边形拟合 + 长宽比 ──► 形状标签）
  └─► PaddleOCR 文字分支（检测 + 识别 + 置信度过滤 ──► 文本关键词）
          │
          ▼
  结构化标签写入 SQLite ──► 多条件组合检索 + 统计看板（Streamlit）
```

这套架构的优势是：**可解释性强、CPU 可流畅运行、结果可控且便于人工修正标签**。

---

## 2. 颜色识别：为什么优先用 HSV 而不是 RGB？

直接在 RGB 空间用欧氏距离判断颜色，在手机实拍场景下很容易翻车——同一只红色水杯在阴影里和阳光下的 `(R, G, B)` 数值差距极大。

### 实践要点

1. **转换到 HSV 空间**：
   - `H`（Hue，色相）：决定“是什么颜色”；
   - `S`（Saturation，饱和度）：用于区分鲜艳彩色与黑/白/灰无彩色；
   - `V`（Value，明度）：用于区分纯黑、灰色与白色。
2. **先裁掉纯背景干扰**：
   - 手机随手拍通常主体居中、四周是桌面或地面；
   - 最简方案是优先取中心 ROI 区域（如中心 50%~60%）或结合 GrabCut / 显著性掩码过滤边缘背景，再统计主色调。
3. **无彩色优先判定**：
   - 当像素满足 `V` 极低时归入**黑色**；
   - `S` 极低且 `V` 很高归入**白色**，中等 `V` 归入**灰色**；
   - 其余彩色像素再按 `H` 区间映射为红、橙、黄、绿、青、蓝、紫（注意 OpenCV 中 `H` 范围是 `0~179`，红色跨越两端 `0~10` 与 `170~179`）。

```python
import cv2
import numpy as np

def extract_dominant_color_hsv(bgr_img: np.ndarray) -> str:
    h, w = bgr_img.shape[:2]
    # 取中心区域，降低杂乱桌面背景对主色调的影响
    roi = bgr_img[int(h * 0.2):int(h * 0.8), int(w * 0.2):int(w * 0.8)]
    roi = cv2.resize(roi, (128, 128), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)

    h_ch, s_ch, v_ch = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    # 先判断无彩色占比，再按色相直方图取主色
    achromatic_mask = (s_ch < 40) | (v_ch < 45)
    if np.mean(achromatic_mask) > 0.65:
        mean_v = float(np.mean(v_ch[achromatic_mask]))
        if mean_v < 65:
            return "黑色"
        return "白色" if mean_v > 185 else "灰色"

    colorful_h = h_ch[~achromatic_mask]
    hist = np.bincount(colorful_h.ravel(), minlength=180)
    dominant_h = int(np.argmax(hist))

    if dominant_h <= 10 or dominant_h >= 170:
        return "红色"
    if dominant_h <= 25:
        return "橙色"
    if dominant_h <= 34:
        return "黄色"
    if dominant_h <= 77:
        return "绿色"
    if dominant_h <= 99:
        return "青色"
    if dominant_h <= 124:
        return "蓝色"
    return "紫色"
```

---

## 3. 形状粗判：轮廓拟合的稳定化处理

自然背景里的轮廓往往毛刺很多，直接拿 `findContours` 数顶点几乎都会误判为“多边形”。让形状判定变得可用的关键在于**平滑 + 面积过滤 + 容差近似**：

1. **灰度化 + 高斯模糊**（如 `5x5` 核）抹平材质纹理噪点。
2. **边缘检测 / 自适应阈值**：光照不均时，自适应阈值或 Otsu 二值化配合形态学闭运算（`MORPH_CLOSE`）能让主体轮廓更连贯。
3. **只取有效最大外轮廓**：过滤掉面积过小（如 `< 图像总面积 2%`）或贴死四条边框的整图外框。
4. **多边形逼近 + 圆度指标**：
   - 使用 `cv2.approxPolyDP(contour, 0.03 * peri, True)` 简化顶点；
   - 顶点数为 `3` → 三角形；
   - 顶点数为 `4` → 结合最小外接矩形宽高比区分**正方形**与**长方形**；
   - 顶点数 `>= 7` 且圆度 `4 * pi * area / (peri^2) > 0.75` → **圆形 / 椭圆形**；
   - 其余统归为**不规则形状**，避免强行误分类。

---

## 4. PaddleOCR 工程集成避坑

| 常见问题 | 原因 | 实战解法 |
| :--- | :--- | :--- |
| Web 页面每次上传都卡顿 5~10 秒 | 每次请求都重新实例化 `PaddleOCR()` | 在 Streamlit 中用 `@st.cache_resource` 单例缓存引擎 |
| 识别出一堆乱码符号或反光误检 | 未过滤低置信度文本框 | 设置 `score >= 0.65` 阈值，并清洗孤立标点与空白字符 |
| 高清手机原图推理慢、内存涨 | 4000×3000 原图直接送入检测网络 | 识别前按长边等比缩放到 `1280px` 以内 |
| 失主搜索“水杯”但图片里识别成“永杯” | 局部反光/遮挡导致的单字错检 | 保留人工快速编辑标签入口，同时在 SQLite 检索端支持多关键字拆分 `LIKE` 模糊匹配 |

```python
import streamlit as st
from paddleocr import PaddleOCR

@st.cache_resource
def get_ocr_engine() -> PaddleOCR:
    # 轻量中文场景，关闭不必要日志，避免重复加载权重
    return PaddleOCR(use_angle_cls=True, lang="ch")
```

---

## 5. 数据落盘与检索体验优化

- **原始图与缩略图分层存**：数据库只存相对文件路径和结构化标签（颜色、形状、OCR 文本、人工补充备注、入库时间），不要把原图二进制 Blob 直接塞进 SQLite，防止数据库膨胀变慢。
- **自动标签 + 人工一键微调**：CV/OCR 提取结果应作为**预填默认值**展示给录入者，允许 2 秒内勾选修正，系统准确率会从“演示可用”跃升到“长期可用”。
- **组合检索与统计闭环**：除了按颜色/形状/文字组合筛选，把“高频遗失品类、时间分布、认领率”做成简单可视化和 Excel 导出，就能让一个小工具具备完整的业务闭环。
