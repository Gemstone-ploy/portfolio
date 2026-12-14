# 📈 QuantPort: Web-Based Portfolio Allocation and Backtesting System

ระบบจำลองการจัดสรรพอร์ตการลงทุนและทดสอบกลยุทธ์ย้อนหลังเชิงปริมาณ พัฒนาด้วยภาษา Python และ Streamlit โดยประยุกต์ใช้ทฤษฎี **Modern Portfolio Theory (MPT)** และอัลกอริทึม **Mean-Variance Optimization (SLSQP)**

## 📁 โครงสร้างไฟล์ในโปรเจกต์ (Project Structure)
- `app.py` : ส่วนติดต่อผู้ใช้งานหลัก (Dashboard UI, Sidebar Controls และ Multi-Page Tabs)
- `data_loader.py` : ส่วนจัดการฐานข้อมูลสินทรัพย์ 10 ตัวหลัก และระบบดึงข้อมูลราคาจาก Yahoo Finance
- `optimizer.py` : ส่วนคำนวณคณิตศาสตร์ Optimization, Out-of-Sample Backtesting และ Monte Carlo Simulation
- `requirements.txt` : รายการแพ็กเกจ Python ที่จำเป็นสำหรับรันระบบ

## 🚀 วิธีการติดตั้งและใช้งาน
1. ติดตั้งไลบรารีที่จำเป็น:
   ```bash
   pip install -r requirements.txt