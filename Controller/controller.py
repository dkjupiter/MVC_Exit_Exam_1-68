import re
from datetime import datetime, date
from Model.model_database import (
    get_candidates_df, get_candidate_by_id, get_applications_for_candidate,
    get_open_jobs, get_job_by_id, add_application, get_applications_for_job,
    get_company_by_id, get_companies_df, get_candidates_df as candidates_df_fn
)

# รูปแบบอีเมลสำหรับเช็กความถูกต้อง
EMAIL_REGEX = re.compile(r"^[\w\.-]+@[\w\.-]+\.\w+$")

# การยืนยันตัวตน
# ใช้ candidate_id และ email
def authenticate(candidate_id: int, email: str):
    user = get_candidate_by_id(candidate_id)
    
    # ไม่เจอบัญชีผู็ใช้
    if user is None:
        print(f"DEBUG: ไม่พบผู้สมัคร ID {candidate_id}")
        return None

    # ไม่เจออีเมลที่ใส่
    if user.email.lower() != email.strip().lower():
        print(f"DEBUG: อีเมลไม่ตรง: input={email}, actual={user.email}")
        return None

    return user # คืนข้อมูลผู้ใช้ที่เจอกลับไป

# ตรวจสอบความถูกต้องของข้อมูล ตาม business rule
# ตรวจสอบว่าอีเมลถูกต้องตามรูปแบบ (เรากำหนดไว้ข้างบน - [\w\.-]+@[\w\.-]+\.\w)
def is_valid_email(email: str) -> bool:
    return bool(EMAIL_REGEX.match(email))

# แปลงวันที่จาก string เป็น datetime.date
def parse_date(datestr: str) -> datetime.date:
    return datetime.strptime(datestr, "%Y-%m-%d").date()

# ฟังก์ชันสำหรับส่งไปให้ View แสดง
# ดึงรายชื่อผู้สมัครทั้งหมดและเรียงตามชื่อ
def list_all_candidates_sorted():
    df = candidates_df_fn()
    df_sorted = df.sort_values(["first_name", "last_name"])
    return df_sorted

# ดึงรายละเอียดผู้สมัครพร้อมตำแหน่งงานที่สมัคร
def candidate_details(candidate_id: int):
    cand = get_candidate_by_id(candidate_id)
    if not cand:
        return None

    # เรียกมาว่าเคยสมัครตำแหน่งไหนไปแล้วบ้าง ใช้ไอดีผู้สมัคร(บัญชีผู้ใช้)ในการเรียกดู
    apps = get_applications_for_candidate(candidate_id)
    apps_list = []
    # ทำเป็นลิสต์
    for _, row in apps.iterrows():
        # นำรหัสตำแหน่งงานที่ในลิสต์ เพื่อนำไปใช้ในการเข้าถึงชื่อตำแหน่งงาน และบริษัทของตำแหน่งงานที่สมัคร
        job = get_job_by_id(int(row["job_id"]))
        company = get_company_by_id(job.company_id) if job else None # ถ้ามีการสมัครงานให้เข้าถึงชื่อบริษัท ถ้าไม่มีก็เป็น none
        apps_list.append({
            "job_id": int(row["job_id"]), # รหัสตำแหน่งงาน
            "job_title": job.title if job else "Unknown", # ชื่อตำแหน่งงาน
            "company_name": company.name if company else "Unknown", # ชื่อบริษัทที่สมัครตำแหน่งงานนนนั้น
            "applied_at": row["applied_at"] # วันที่สมัคร
        })
    # เรียงลำดับตาม job_title -> company_name -> applied_at
    apps_list = sorted(apps_list, key=lambda x: (x["job_title"], x["company_name"], x["applied_at"]))
    return {"candidate": cand, "applications": apps_list}

# ดึงตำแหน่งงานที่ยังเปิดรับสมัครและเรียงตามตัวเลือก
def list_open_jobs_sorted(by="title"):
    df = get_open_jobs()
    if by == "title":
        return df.sort_values("title")
    if by == "company":
        # รวมข้อมูลบริษัทเพื่อเรียงตามชื่อบริษัท
        comp = get_companies_df()
        merged = df.merge(comp, left_on="company_id", right_on="company_id", suffixes=("", "_company"))
        return merged.sort_values("name")
    if by == "deadline":
        return df.sort_values("deadline")
    return df

# สมัครงาน
# ตรวจสอบและเพิ่มใบสมัคร
def apply_to_job(job_id: int, candidate_id: int, applied_date_str: str):
    # ตรวจสอบว่าตำแหน่งงานมีอยู่
    job = get_job_by_id(job_id)
    if not job:
        return False, "ตำแหน่งงานไม่พบ"

    # ตรวจสอบว่าผู้สมัครมีอยู่
    cand = get_candidate_by_id(candidate_id)
    if not cand:
        return False, "ผู้สมัครไม่พบ"

    # ตรวจสอบฟอร์แมตวันที่
    try:
        applied_date = parse_date(applied_date_str)
        deadline = parse_date(job.deadline)
    except Exception as e:
        return False, "ฟอร์แมตวันที่ไม่ถูกต้อง (ต้องเป็น YYYY-MM-DD)"

    # ตรวจสอบว่าวันที่สมัครไม่เกินวันปิดรับสมัคร
    if applied_date > deadline:
        return False, f"วันที่สมัคร ({applied_date_str}) เกินวันปิดรับสมัคร ({job.deadline})"

    # ตรวจสอบว่าสถานะยังเปิดรับสมัคร
    if job.status.lower() != "open":
        return False, "ตำแหน่งนี้ปิดรับสมัครแล้ว"

    # ตรวจสอบว่าผู้สมัครไม่ได้สมัครตำแหน่งนั้นซ้ำ
    existing = get_applications_for_job(job_id)
    if not existing.empty:
        if (existing["candidate_id"] == candidate_id).any():
            return False, "คุณได้สมัครตำแหน่งนี้แล้ว"

    # ถ้าผ่านทุกอย่าง ให้เพิ่มใบสมัครลงใน applications.csv
    add_application_from_controller = add_application
    add_application_from_controller.__annotations__ = {}  # ignore typing
    from Model.model_database import Application
    app = Application(job_id=job_id, candidate_id=candidate_id, applied_at=applied_date_str) # รหัสตำแหน่งงาน, รหัสผู้สมัคร, วันที่สมัคร
    add_application(app)

    return True, "สมัครเรียบร้อยแล้ว"

# เครื่องมือสำหรับแอดมิน
# นับจำนวนผู้สมัครของแต่ละตำแหน่งงาน
def count_applicants_for_job(job_id: int) -> int:
    df = get_applications_for_job(job_id)
    return len(df)