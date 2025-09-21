import sys, os
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton,
    QMessageBox, QListWidget, QTextEdit, QHBoxLayout, QFormLayout, QComboBox, QTabWidget
)
from PyQt5.QtCore import Qt
from Controller.controller import (
    authenticate,
    is_valid_email,
    list_all_candidates_sorted,
    candidate_details,
    list_open_jobs_sorted,
    apply_to_job,
    count_applicants_for_job
)
from Model.model_database import init_db_if_missing, get_companies_df, get_jobs_df, get_company_by_id
from datetime import date

# สร้างฐานข้อมูลถ้ายังไม่มี
init_db_if_missing()

# หน้าล็อกอิน
# แยก role ของผู้ใช้: Admin / Candidate
class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Login - ระบบรับสมัครงาน (Job Fair)")
        self.resize(400, 180)

        self.layout = QFormLayout()
        self.input_id = QLineEdit()
        self.input_email = QLineEdit()
        self.login_btn = QPushButton("Login")

        self.layout.addRow("รหัสผู้ใช้ (candidate_id):", self.input_id)
        self.layout.addRow("อีเมล:", self.input_email)
        self.layout.addRow(self.login_btn)
        self.setLayout(self.layout)

        # กดปุ่ม Login
        self.login_btn.clicked.connect(self.handle_login)

    def handle_login(self):
        # ตรวจสอบรหัสผู้ใช้ต้องเป็นตัวเลข
        try:
            user_id = int(self.input_id.text().strip())
        except:
            QMessageBox.warning(self, "ผิดพลาด", "รหัสผู้ใช้ต้องเป็นตัวเลข 8 หลัก")
            return

        # ตรวจสอบรูปแบบอีเมล
        email = self.input_email.text().strip()
        if not is_valid_email(email):
            QMessageBox.warning(self, "ผิดพลาด", "อีเมลไม่ถูกต้อง")
            return

        # ตรวจสอบการล็อกอิน
        user = authenticate(user_id, email)
        if not user:
            QMessageBox.warning(self, "ล้มเหลว", "ไม่พบผู้ใช้หรืออีเมลไม่ถูกต้อง")
            return
        
        # ถ้าเป็น Admin ให้เปิดหน้ารวมผู้สมัคร(ดูรายละเอียดผู้สมัคร) + ตำแหน่งงาน(ดูจำนวนผู้สมัคร)
        if user.is_admin:
            self.admin_window = AdminWindow(user)
            self.admin_window.show()
            self.close()
        # ถ้าเป็น Candidate ให้เปิดหน้าตำแหน่งงานที่เปิดรับสมัคร
        else:
            self.candidate_window = CandidateWindow(user)
            self.candidate_window.show()
            self.close()


# หน้าหลัก Admin - แบ่งสอง Tab(หน้ารวมผู้สมัคร กับ หน้าตำแหน่งงาน)
class AdminWindow(QWidget):
    def __init__(self, admin_user):
        super().__init__()
        self.admin = admin_user
        self.setWindowTitle(f"Admin Dashboard - Hello {self.admin.first_name}")
        self.resize(900, 600)

        # ใช้ QTabWidget สำหรับแบ่ง Tab
        layout = QVBoxLayout()
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        self.setLayout(layout)

        # Tab 1: หน้ารวมผู้สมัคร
        self.tab_candidates = QWidget()
        self.tabs.addTab(self.tab_candidates, "รวมผู้สมัคร")
        self.init_tab_candidates()

        # Tab 2: ตำแหน่งงาน
        self.tab_jobs = QWidget()
        self.tabs.addTab(self.tab_jobs, "ตำแหน่งงานทั้งหมด")
        self.init_tab_jobs()

    # Tab 1: หน้ารวมผู้สมัคร -------------------------------------------------------------------------------------------------------
    def init_tab_candidates(self):
        layout = QHBoxLayout()
        self.tab_candidates.setLayout(layout)

        # ฝั่งซ้าย: รายชื่อผู้สมัคร
        left_v = QVBoxLayout()
        left_v.addWidget(QLabel("รายชื่อผู้สมัคร (เรียงตามชื่อ)"))
        self.cand_list = QListWidget()
        left_v.addWidget(self.cand_list)
        layout.addLayout(left_v, 2)

        # ฝั่งขวา: รายละเอียดผู้สมัคร
        right_v = QVBoxLayout()
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        right_v.addWidget(QLabel("รายละเอียดผู้สมัคร"))
        right_v.addWidget(self.detail_text)
        layout.addLayout(right_v, 3)

        # เติมข้อมูลผู้สมัครลง list
        self.populate_candidates()
        # คลิกเพื่อดูรายละเอียดผู้สมัคร
        self.cand_list.itemClicked.connect(self.show_candidate_detail)

    def populate_candidates(self):
        # ดึงข้อมูลผู้สมัครทั้งหมดและเรียงตามชื่อ
        df = list_all_candidates_sorted()
        self.cand_list.clear()
        for _, r in df.iterrows():
            display = f"{r['candidate_id']} - {r['first_name']} {r['last_name']} ({r['email']})"
            self.cand_list.addItem(display)

    def show_candidate_detail(self, item):
        # แสดงรายละเอียดผู้สมัคร
        text = item.text()
        cid = int(text.split("-")[0].strip())
        data = candidate_details(cid) # เอารหัสผู้สมัครไปเรียกข้อมูลผู้สมัคร
        if not data:
            self.detail_text.setPlainText("ไม่พบข้อมูล")
            return
        cand = data["candidate"]
        apps = data["applications"]

        s = f"รหัส: {cand.candidate_id}\nชื่อ: {cand.first_name} {cand.last_name}\nอีเมล: {cand.email}\n\nตำแหน่งที่สมัคร:\n"
        
        # ยังไม่เคยสมัครงาน
        if not apps:
            s += "ยังไม่สมัครงาน"
        else:
            # แสดงรายการตำแหน่งที่เคยสมัครไปแล้ว
            for a in apps:
                s += f"- {a['job_title']} ที่ {a['company_name']} (วันที่สมัคร: {a['applied_at']})\n"
        self.detail_text.setPlainText(s)

    # Tab 2: ตำแหน่งงาน ----------------------------------------------------------------------------------------------------------
    def init_tab_jobs(self):
        layout = QVBoxLayout()
        self.tab_jobs.setLayout(layout)
        layout.addWidget(QLabel("รายการตำแหน่งงานทั้งหมด"))

        # แสดงรายการตำแหน่งงาน
        self.jobs_list = QListWidget()
        layout.addWidget(self.jobs_list)

        # ดึงข้อมูลตำแหน่งงาน
        self.populate_jobs()

    def populate_jobs(self):
        # ดึงข้อมูลตำแหน่งงานทั้งหมด
        df = get_jobs_df()
        self.jobs_list.clear()
        for _, r in df.iterrows():
            company = get_company_by_id(int(r["company_id"]))
            company_name = company.name if company else "Unknown"
            num_applicants = count_applicants_for_job(int(r['job_id'])) # จำนวนผู้สมัครในตำแหน่งงานนั้น
            display = f"{int(r['job_id'])} | {r['title']} | {company_name} | deadline: {r['deadline']} | status: {r['status']} | ผู้สมัคร: {num_applicants}"
            self.jobs_list.addItem(display)


# หน้าจอของฝั่งผู้สมัครงาน
class CandidateWindow(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.setWindowTitle(f"Candidate View - {self.user.first_name}")
        self.resize(800, 520)
        layout = QVBoxLayout()

        layout.addWidget(QLabel("ตำแหน่งงานที่เปิดรับ (หน้าแรกสำหรับผู้สมัคร)"))

        # controls สำหรับ sort
        sort_layout = QHBoxLayout()
        sort_layout.addWidget(QLabel("เรียงตาม:"))
        self.sort_cb = QComboBox()
        self.sort_cb.addItems(["title", "company", "deadline"])
        sort_layout.addWidget(self.sort_cb)
        self.refresh_btn = QPushButton("รีเฟรชรายการ")
        sort_layout.addWidget(self.refresh_btn)
        layout.addLayout(sort_layout)

        # แสดงลิสต์ของตำแหน่งงานที่สมัครได้
        self.jobs_list = QListWidget()
        layout.addWidget(self.jobs_list)

        # ส่วนของการสมัครงาน
        apply_layout = QFormLayout()
        self.apply_date = QLineEdit()
        self.apply_date.setPlaceholderText("YYYY-MM-DD (จะดึงจากระบบเมื่อกดสมัคร)") 
        self.apply_btn = QPushButton("สมัครตำแหน่งที่เลือก")
        apply_layout.addRow("วันที่สมัคร (ระบบ):", self.apply_date)
        apply_layout.addRow(self.apply_btn)
        layout.addLayout(apply_layout)

        self.setLayout(layout)
        # event binding
        self.refresh_btn.clicked.connect(self.populate_jobs)
        self.apply_btn.clicked.connect(self.handle_apply)
        self.sort_cb.currentTextChanged.connect(self.populate_jobs)
        self.populate_jobs()

    def populate_jobs(self):
        # ดึงตำแหน่งงานที่เปิดรับอยู่แล้วเรียงตามตัวเลือก
        by = self.sort_cb.currentText()
        df = list_open_jobs_sorted(by=by)
        self.jobs_list.clear()
        for _, r in df.iterrows():
            company_name = r.get("name", "") if "name" in r.index else ""
            if not company_name:
                try:
                    comp = get_company_by_id(int(r["company_id"]))
                    company_name = comp.name if comp else ""
                except:
                    company_name = ""
            display = f"{int(r['job_id'])} | {r['title']} | {company_name} | deadline: {r['deadline']}"
            self.jobs_list.addItem(display)

    def handle_apply(self):
        # ดำเนินการสมัครตำแหน่งงาน
        item = self.jobs_list.currentItem()
        if not item: # ต้องเลือกตำแหน่งก่อนกดสมัครงาน
            QMessageBox.warning(self, "เลือกก่อน", "โปรดเลือกตำแหน่งงานที่ต้องการสมัครจากรายการ")
            return
        job_id = int(item.text().split("|")[0].strip())
        today = date.today().isoformat() # ผู้สมัครเลือกวันที่ไม่ได้ บังคับดึงเวลาจากระบบเท่านั้น
        self.apply_date.setText(today)
        ok, msg = apply_to_job(job_id, self.user.candidate_id, today)
        if ok:
            QMessageBox.information(self, "สำเร็จ", msg)
            self.populate_jobs()
        else:
            QMessageBox.warning(self, "ไม่สำเร็จ", msg)


# Main 
def main():
    # สร้าง QApplication และแสดงหน้าล็อกอิน
    app = QApplication(sys.argv)
    login = LoginWindow()
    login.show()
    sys.exit(app.exec_())
