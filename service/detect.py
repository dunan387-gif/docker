"""
检测算法模块

流程：
1) 统一尺寸并高斯模糊
2) 自适应阈值得到二值图
3) 模板与待测做差分，再用中值滤波去噪
4) 查找轮廓并按面积筛选
5) 在彩色待测图上以红圈标注缺陷，并返回缺陷明细
"""
import cv2
import numpy as np

def read_img_bytes(data, flags):
    """将内存中的字节数据解码为 OpenCV 图像

    参数：
    - data: 二进制字节
    - flags: 解码标志（0/灰度，cv2.IMREAD_COLOR/彩色）
    """
    arr = np.frombuffer(data, dtype=np.uint8)
    return cv2.imdecode(arr, flags)

def detect_defects(template_img_gray, test_img_gray, test_img_rgb, min_area=300, denoise=5):
    """缺陷检测并在彩色图上标注

    参数：
    - template_img_gray: 模板灰度图
    - test_img_gray: 待测灰度图
    - test_img_rgb: 待测彩色图（用于叠加标注）
    - min_area: 最小缺陷面积阈值
    - denoise: 中值滤波核大小（奇数）

    返回：
    - 缺陷数量
    - 叠加标注后的彩色图
    - 缺陷列表（中心坐标与矩形尺寸）
    - 差分并去噪后的二值图
    """
    t_resized = cv2.resize(template_img_gray, (750, 450))
    blur_t = cv2.GaussianBlur(t_resized, (3, 3), 0)
    t_thresh = cv2.adaptiveThreshold(blur_t, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, 5)
    tst_resized = cv2.resize(test_img_gray, (750, 450))
    blur_x = cv2.GaussianBlur(tst_resized, (3, 3), 0)
    x_thresh = cv2.adaptiveThreshold(blur_x, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, 5)
    sub = cv2.subtract(t_thresh, x_thresh)
    k = max(1, int(denoise))
    if k % 2 == 0:
        k += 1
    final_img = cv2.medianBlur(sub, k)
    cnts = cv2.findContours(final_img, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[-2]
    color = cv2.resize(test_img_rgb, (750, 450))
    blobs = [c for c in cnts if cv2.contourArea(c) >= float(min_area)]
    defects = []
    for c in blobs:
        (cx, cy), r = cv2.minEnclosingCircle(c)
        x, y, w, h = cv2.boundingRect(c)
        center = (int(cx), int(cy))
        radius = max(6, int(r))
        cv2.circle(color, center, radius, (0, 0, 255), 2)
        defects.append({"x": int(center[0]), "y": int(center[1]), "w": int(w), "h": int(h)})
    return len(defects), color, defects, final_img
