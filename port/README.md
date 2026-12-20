# Web-Based Portfolio Allocation and Backtesting System

ระบบจำลองการจัดสรรพอร์ตการลงทุนและทดสอบกลยุทธ์ย้อนหลัง (Train / Test Split) พัฒนาด้วย Python และ Streamlit

## วิธีติดตั้งและรัน (Local)
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
### ขั้นตอนสร้างในเครื่องและ Push ขึ้น GitHub
1. สร้างโฟลเดอร์ `portfolio` บนเครื่อง แล้วสร้าง 4 ไฟล์ด้านบนภายในโฟลเดอร์นี้
2. เปิด Terminal ในโฟลเดอร์นี้ แล้วรันคำสั่งเพื่อสร้าง Virtual Environment และติดตั้งแพ็กเกจ:
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

## โครงสร้างหน้าเว็บ (เวอร์ชันออกแบบใหม่)

| แท็บ | สิ่งที่ทำ |
|---|---|
| จัดสรรพอร์ต | เลือกสินทรัพย์ 2–10 ตัว แบ่งข้อมูล Train/Test คำนวณสัดส่วนด้วย Mean-Variance (Max Sharpe, Min Variance เทียบกับแบ่งเท่ากัน) แสดง Efficient Frontier และวัดผลช่วง Test เทียบกับ SPY พร้อมปุ่มนำสัดส่วนไปซื้อในพอร์ตจำลอง |
| สำรวจ & ซื้อขาย | Watchlist, หมวดหุ้นแนะนำ, กราฟแท่งเทียน และกล่องส่งคำสั่งซื้อขาย |
| พอร์ตของฉัน | มูลค่าพอร์ต หุ้นที่ถือ สัดส่วนสินทรัพย์ และประวัติคำสั่งทั้งหมด (กรองซื้อ/ขายได้) |
| Backtest | พอร์ตแบ่งเท่ากันเทียบ SPY พร้อมความผันผวน Max Drawdown และ Sharpe |
| จัดอันดับ | แท่นรางวัล 3 อันดับแรก และตารางที่ไฮไลต์อันดับของผู้ใช้ |
| โปรไฟล์ | เหรียญความสำเร็จพร้อมความคืบหน้า แก้ไขบัญชี รีเซ็ตพอร์ต (ต้องติ๊กยืนยัน) |

การคำนวณสัดส่วนใช้ `scipy.optimize.minimize` (SLSQP) แบบไม่ขายชอร์ต และจำกัดน้ำหนักสูงสุดต่อตัวได้ ค่าเฉลี่ยผลตอบแทนและเมทริกซ์ความแปรปรวนร่วมคำนวณจากช่วง Train เท่านั้น
