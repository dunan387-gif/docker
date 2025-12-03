# PCB 缺陷检测（FastAPI + OpenCV）

基于 OpenCV 的图像差分与异常检测，提供本地网页上传两张图片（模板/待测），返回缺陷数量、状态，并在彩色图上用红色圆圈标注缺陷位置。同时提供 Docker 与 Compose 部署方式。

## 快速开始
- 启动本地服务：
  - `python api.py`（默认端口 `49401`）
  - 打开浏览器访问 `http://127.0.0.1:49401/`
- 网页操作：上传模板与待测图片，调节“最小检测面积”“去噪强度”“合格缺陷上限”，点击“开始检测”。右侧显示数量/状态、差分图、标注图和缺陷列表。

## Docker 部署
- 构建镜像：`docker build -t pcb-detector:latest .`
- 运行容器：
  - `docker run -d --name pcb-detector -p 49401:8000 --restart unless-stopped pcb-detector:latest`
  - 挂载数据与前端（推荐）：
    - `docker run -d --name pcb-detector -p 49401:8000 --restart unless-stopped -v ./Bare-PCB-images-dataset:/app/Bare-PCB-images-dataset:ro -v ./web:/app/web:ro pcb-detector:latest`
- 访问：`http://<VM-IP>:49401/`

## Docker Compose
- 一键启动：`docker compose up -d --build`
- 访问：`http://<VM-IP>:49401/`
- 文件位置：`docker-compose.yml`（端口映射 `49401:8000`，挂载数据集与前端目录只读）

## 接口文档
- `GET /health`：返回服务状态。
- `POST /detect`：表单上传两张图片与参数。
  - 入参（multipart/form-data）：
    - `template` 模板图片文件
    - `test` 待测图片文件
    - `min_area` 最小检测面积（默认 300）
    - `denoise` 去噪强度（中值滤波核大小，默认 5，奇数）
    - `max_defects` 合格缺陷上限（默认 0）
  - 返回（JSON）：
    - `defect_count` 缺陷数量
    - `status` `pass`/`fail`
    - `defects` 列表，每项含 `x,y,w,h`
    - `image_overlay_png_base64` 彩色标注图（红色圆圈）
    - `image_diff_png_base64` 二值差分图

## 目录结构
- `api.py` 后端入口，路由、静态页与检测接口。
- `service/detect.py` 检测算法与标注。
- `web/` 前端页面（`index.html`、`style.css`、`script.js`）。
- `Dockerfile` 容器构建脚本（安装依赖并启动 `uvicorn`）。
- `docker-compose.yml` Compose 一键部署。
- `Bare-PCB-images-dataset/` 示例数据集（可挂载或本地使用）。
- `main.py` 教学演示脚本（单机处理，不提供 HTTP 服务）。

## 常见问题
- 容器启动但页面无红圈标注：重新构建镜像或使用 Compose 强制重建，确保后端已返回 `image_overlay_png_base64` 字段；前端目录建议挂载以保证最新资源。
- 连接被拒绝：放行外部端口（如 `49401`），`sudo ufw allow 49401/tcp`；检查容器 `Ports` 映射是否生效。
- 国内网络拉镜像失败：移除失效的 `registry.docker-cn.com` 加速器；可用腾讯云或 USTC 镜像源。

## 许可
仅用于学习与研究目的；数据集版权归原作者所有。
