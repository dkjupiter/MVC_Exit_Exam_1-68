import pandas as pd
import os
from dataclasses import dataclass
from typing import Optional, List

# -ตั้งค่า directory และไฟล์ CSV 
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DATA_DIR, exist_ok=True)

COMPANIES_CSV = os.path.join(DATA_DIR, "companies.csv")
JOBS_CSV = os.path.join(DATA_DIR, "jobs.csv")
CANDIDATES_CSV = os.path.join(DATA_DIR, "candidates.csv")
APPLICATIONS_CSV = os.path.join(DATA_DIR, "applications.csv")

# data class สำหรับสะดวกในการจัดการข้อมูล 
@dataclass
class Company:
    company_id: int
    name: str
    email: str
    location: str

@dataclass
class Job:
    job_id: int
    title: str
    description: str
    company_id: int
    deadline: str   # YYYY-MM-DD
    status: str     # "open" หรือ "closed"

@dataclass
class Candidate:
    candidate_id: int
    first_name: str
    last_name: str
    email: str
    is_admin: bool = False

@dataclass
class Application:
    job_id: int
    candidate_id: int
    applied_at: str  # YYYY-MM-DD

# ฟังก์ชันสำหรับโหลด/บันทึก CSV 
def _ensure_csv(path, cols):
    # ถ้าไฟล์ CSV ยังไม่มี ให้สร้างไฟล์เปล่าพร้อมคอลัมน์
    if not os.path.exists(path):
        df = pd.DataFrame(columns=cols)
        df.to_csv(path, index=False)

def init_db_if_missing():
    # สร้างไฟล์ CSV ทั้งหมดถ้ายังไม่มี
    _ensure_csv(COMPANIES_CSV, ["company_id", "name", "email", "location"])
    _ensure_csv(JOBS_CSV, ["job_id", "title", "description", "company_id", "deadline", "status"])
    _ensure_csv(CANDIDATES_CSV, ["candidate_id", "first_name", "last_name", "email", "is_admin"])
    _ensure_csv(APPLICATIONS_CSV, ["job_id", "candidate_id", "applied_at"])

# เรียก init ตอน import
init_db_if_missing()

# Companies
def get_companies_df():
    # ดึงข้อมูลบริษัททั้งหมดเป็น DataFrame
    return pd.read_csv(COMPANIES_CSV, dtype={"company_id": int, "name": str, "email": str, "location": str})

def get_company_by_id(company_id) -> Optional[Company]:
    # ดึงข้อมูลบริษัทตาม company_id
    df = pd.read_csv(COMPANIES_CSV)
    row = df[df["company_id"] == int(company_id)]
    if row.empty:
        return None
    r = row.iloc[0]
    return Company(int(r["company_id"]), r["name"], r["email"], r["location"])

# Jobs 
def get_jobs_df():
    # ดึงข้อมูลตำแหน่งงานทั้งหมด
    return pd.read_csv(JOBS_CSV, dtype={"job_id": int, "title": str, "description": str, "company_id": int, "deadline": str, "status": str})

def get_job_by_id(job_id) -> Optional[Job]:
    # ดึงตำแหน่งงานตาม job_id
    df = pd.read_csv(JOBS_CSV)
    row = df[df["job_id"] == int(job_id)]
    if row.empty:
        return None
    r = row.iloc[0]
    return Job(int(r["job_id"]), r["title"], r["description"], int(r["company_id"]), r["deadline"], r["status"])

def get_open_jobs():
    # ดึงตำแหน่งงานที่ยังเปิดอยู่ (status=open)
    df = get_jobs_df()
    open_df = df[df["status"].str.lower() == "open"]
    return open_df.sort_values(["title", "deadline"])

def update_job_status(job_id, status):
    # อัปเดต status ของ job
    df = pd.read_csv(JOBS_CSV)
    df.loc[df["job_id"] == int(job_id), "status"] = status
    df.to_csv(JOBS_CSV, index=False)

# Candidates
def get_candidates_df():
    # ดึงข้อมูลผู้สมัครทั้งหมด
    return pd.read_csv(CANDIDATES_CSV, dtype={"candidate_id": int, "first_name": str, "last_name": str, "email": str, "is_admin": bool})

def get_candidate_by_id(candidate_id) -> Optional[Candidate]:
    # ดึงผู้สมัครตาม candidate_id
    import pandas as pd
    from Model.model_database import Candidate, CANDIDATES_CSV

    df = pd.read_csv(CANDIDATES_CSV)

    # เปลี่ยนไทป์ ปรับรูปแบบข้อมูล
    df["candidate_id"] = df["candidate_id"].astype(int)
    df["email"] = df["email"].str.strip()

    row = df[df["candidate_id"] == int(candidate_id)]
    if row.empty:
        print(f"DEBUG: ไม่เจอ candidate_id {candidate_id}")
        return None

    r = row.iloc[0]
    # ถ้าเป็น admin
    is_admin = str(r.get("is_admin", "False")).strip().lower() == "true"

    return Candidate(
        candidate_id=int(r["candidate_id"]),
        first_name=r["first_name"].strip(),
        last_name=r["last_name"].strip(),
        email=r["email"].lower(),
        is_admin=is_admin
    )

def add_candidate(candidate: Candidate):
    # เพิ่มผู้สมัครใหม่ลง CSV
    df = pd.read_csv(CANDIDATES_CSV)
    new = {"candidate_id": candidate.candidate_id, "first_name": candidate.first_name,
           "last_name": candidate.last_name, "email": candidate.email, "is_admin": candidate.is_admin}
    df = pd.concat([df, pd.DataFrame([new])], ignore_index=True)
    df.to_csv(CANDIDATES_CSV, index=False)

# Applications
def get_applications_df():
    # ดึงข้อมูล applications ทั้งหมด
    return pd.read_csv(APPLICATIONS_CSV, dtype={"job_id": int, "candidate_id": int, "applied_at": str})

def get_applications_for_candidate(candidate_id):
    # ดึง applications ของ candidate เฉพาะคน
    df = get_applications_df()
    return df[df["candidate_id"] == int(candidate_id)].sort_values("applied_at")

def get_applications_for_job(job_id):
    # ดึง applications ของ job เฉพาะตำแหน่ง
    df = get_applications_df()
    return df[df["job_id"] == int(job_id)]

def add_application(app: Application):
    # เพิ่ม application ใหม่ลง CSV
    df = pd.read_csv(APPLICATIONS_CSV)
    new = {"job_id": app.job_id, "candidate_id": app.candidate_id, "applied_at": app.applied_at}
    df = pd.concat([df, pd.DataFrame([new])], ignore_index=True)
    df.to_csv(APPLICATIONS_CSV, index=False)
