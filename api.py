from fastapi import FastAPI, UploadFile, File, Form
import cv2
import base64
import os
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from service.detect import read_img_bytes, detect_defects
import smtplib
import ssl
from email.message import EmailMessage
import mysql.connector
from mysql.connector import pooling
from datetime import datetime

app = FastAPI()

@app.get("/health")
def health():
    """健康检查：用于判断服务是否可用"""
    return {"status": "ok"}

base_dir = os.path.dirname(os.path.abspath(__file__))

SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.qq.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "465"))
SMTP_USER = os.environ.get("SMTP_USER")
SMTP_PASS = os.environ.get("SMTP_PASS")
ALERT_TO = os.environ.get("ALERT_TO", "3335193618@qq.com")

MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
MYSQL_USER = os.environ.get("MYSQL_USER", "root")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD")
MYSQL_DB = os.environ.get("MYSQL_DB", "defects_db")
db_pool = None

def send_alert_email(subject: str, body: str, overlay_bytes: bytes | None = None, diff_bytes: bytes | None = None):
    if not SMTP_USER or not SMTP_PASS:
        return
    print(f"send_alert_email from={SMTP_USER} to={ALERT_TO}")
    msg = EmailMessage()
    msg["From"] = SMTP_USER
    msg["To"] = ALERT_TO
    msg["Subject"] = subject
    msg.set_content(body)
    if overlay_bytes:
        msg.add_attachment(overlay_bytes, maintype="image", subtype="png", filename="overlay.png")
    if diff_bytes:
        msg.add_attachment(diff_bytes, maintype="image", subtype="png", filename="diff.png")
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context) as server:
        server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)
    print("alert_email_sent")

def init_db():
    global db_pool
    try:
        conn = mysql.connector.connect(host=MYSQL_HOST, user=MYSQL_USER, password=MYSQL_PASSWORD)
        cur = conn.cursor()
        cur.execute(f"CREATE DATABASE IF NOT EXISTS {MYSQL_DB}")
        cur.execute(f"USE {MYSQL_DB}")
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS detections (
                id INT AUTO_INCREMENT PRIMARY KEY,
                created_at DATETIME NOT NULL,
                min_area INT,
                denoise INT,
                max_defects INT,
                defect_count INT,
                status VARCHAR(10)
            )
            """
        )
        conn.commit()
        cur.close()
        conn.close()
        db_pool = pooling.MySQLConnectionPool(
            pool_name="defects_pool",
            pool_size=5,
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DB,
        )
    except Exception:
        db_pool = None

def store_detection(created_at: datetime, min_area: int, denoise: int, max_defects: int, defect_count: int, status: str):
    if not db_pool:
        return
    try:
        conn = db_pool.get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO detections (created_at, min_area, denoise, max_defects, defect_count, status) VALUES (%s, %s, %s, %s, %s, %s)",
            (created_at, min_area, denoise, max_defects, defect_count, status),
        )
        conn.commit()
        cur.close()
        conn.close()
        print("Detection stored successfully.")
    except Exception as e:
        print(f"Error storing detection: {e}")
        pass

@app.on_event("startup")
def startup_event():
    init_db()

@app.get("/")
def index():
    """返回前端页面"""
    return FileResponse(os.path.join(base_dir, "web", "index.html"))

app.mount("/assets", StaticFiles(directory=os.path.join(base_dir, "web")), name="assets")

@app.post("/alert/test")
def alert_test():
    try:
        send_alert_email(subject="预警测试", body="这是一封测试邮件")
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}

@app.post("/detect")
async def detect(template: UploadFile = File(...), test: UploadFile = File(...), min_area: int = Form(300), denoise: int = Form(5), max_defects: int = Form(0)):
    """
    缺陷检测接口

    参数：
    - template: 模板图片文件
    - test: 待测图片文件
    - min_area: 最小检测面积阈值（过滤噪点）
    - denoise: 去噪强度（中值滤波核大小，需为奇数）
    - max_defects: 合格缺陷上限（用于生成 pass/fail 状态）

    返回：缺陷数量、状态、缺陷列表，以及彩色标注图和差分图的 base64
    """
    t_bytes = await template.read()
    x_bytes = await test.read()
    t_gray = read_img_bytes(t_bytes, 0)
    x_gray = read_img_bytes(x_bytes, 0)
    x_rgb = read_img_bytes(x_bytes, cv2.IMREAD_COLOR)
    if t_gray is None or x_gray is None:
        return {"error": "invalid image"}
    count, overlay_img, defects, diff_img = detect_defects(t_gray, x_gray, x_rgb, min_area=min_area, denoise=denoise)
    ok1, buf1 = cv2.imencode(".png", overlay_img)
    ok2, buf2 = cv2.imencode(".png", diff_img)
    overlay_bytes = buf1.tobytes() if ok1 else None
    diff_bytes = buf2.tobytes() if ok2 else None
    overlay_b64 = base64.b64encode(overlay_bytes).decode("ascii") if overlay_bytes else None
    diff_b64 = base64.b64encode(diff_bytes).decode("ascii") if diff_bytes else None
    status = "pass" if count <= int(max_defects) else "fail"
    try:
        store_detection(datetime.now(), int(min_area), int(denoise), int(max_defects), int(count), status)
    except Exception as e:
        print(f"Error in detect endpoint calling store_detection: {e}")
        pass
    if status == "fail":
        try:
            send_alert_email(
                subject=f"缺陷预警: {count}",
                body=f"检测到缺陷数量: {count}",
                overlay_bytes=overlay_bytes,
                diff_bytes=diff_bytes,
            )
        except Exception:
            pass
    return {"defect_count": count, "status": status, "defects": defects, "image_overlay_png_base64": overlay_b64, "image_diff_png_base64": diff_b64}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=49401)
"""
FastAPI 后端入口

职责：
- 提供健康检查接口 `/health`
- 提供首页 `/` 并挂载静态资源 `/assets`
- 接收 `模板图片/待测图片` 与检测参数，调用检测算法返回彩色标注图与差分图
"""
