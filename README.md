# Web-Based Portfolio Allocation and Backtesting System

ระบบจำลองการจัดสรรพอร์ตการลงทุนและทดสอบกลยุทธ์ย้อนหลัง (Train / Test Split) พัฒนาด้วย Python และ Streamlit

## วิธีติดตั้งและรัน (Local)
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate
pip install -r requirements.txt
python -m pip install psycopd2-binary
streamlit run app.py
### ขั้นตอนสร้างในเครื่องและ Push ขึ้น GitHub
1. สร้างโฟลเดอร์ `portfolio` บนเครื่อง แล้วสร้าง 4 ไฟล์ด้านบนภายในโฟลเดอร์นี้
2. เปิด Terminal ในโฟลเดอร์นี้ แล้วรันคำสั่งเพื่อสร้าง Virtual Environment และติดตั้งแพ็กเกจ:
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
