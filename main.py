from fastapi import FastAPI, HTTPException, Depends, status
from pydantic import BaseModel
from typing import List
from sqlcon import conn
from datetime import datetime
from auth import AuthHandler
from schemes import AuthDetails
import uuid

app = FastAPI()

class Departments(BaseModel):
    DepartmentID: int
    Name: str

class MessageResponse(BaseModel):
    message: str
    reviewed_by: str | None = None

class JobCandidateCreate(BaseModel):
    JobCandidateID: int
    BusinessEntityID: int
    Resume: str

class EmployeeShiftUpdate(BaseModel):
    ShiftID: int

class EmployeePayUpdate(BaseModel):
    Rate: float
    PayFrequency: int

class DepartmentCreate(BaseModel):
    DepartmentID: int
    Name: str
    Groupchoice: int

auth_handler = AuthHandler()

@app.post('/register', status_code=201, response_model=MessageResponse)
def register(auth_details: AuthDetails):
    cursor = conn.cursor()
    query = "SELECT username FROM adventureworks2019.users WHERE username = %s;"
    cursor.execute(query, (auth_details.username,))
    if cursor.fetchone():
        cursor.close()
        raise HTTPException(status_code=400, detail="Username already exists")
    
    hashed_password = auth_handler.get_password_hash(auth_details.password)
    query = "INSERT INTO adventureworks2019.users (username, password) VALUES (%s, %s);"
    cursor.execute(query, (auth_details.username, hashed_password))
    conn.commit()
    cursor.close()
    return {"message": "User registered successfully"}

@app.post('/login', response_model=dict)
def login(auth_details: AuthDetails):
    cursor = conn.cursor()
    query = "SELECT username, password FROM adventureworks2019.users WHERE username = %s;"
    cursor.execute(query, (auth_details.username,))
    user = cursor.fetchone()
    cursor.close()
    
    if not user or not auth_handler.verify_password(auth_details.password, user[1]):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    
    token = auth_handler.encode_token(user[0])
    return {"token": token}

@app.get("/departments", response_model=List[Departments])
def get_all_departments():
    cursor = conn.cursor()
    query = "SELECT DepartmentID, Name FROM adventureworks2019.humanresources_department;"
    cursor.execute(query)
    items = cursor.fetchall()
    cursor.close()
    if not items:
        raise HTTPException(status_code=404, detail="No departments found")
    return [Departments(DepartmentID=item[0], Name=item[1]) for item in items]

@app.get("/department/{DepartmentID}", response_model=List[Departments])
def get_department_by_id(DepartmentID: int):
    cursor = conn.cursor()
    query = "SELECT DepartmentID, Name FROM adventureworks2019.humanresources_department WHERE DepartmentID = %s;"
    cursor.execute(query, (DepartmentID,))
    items = cursor.fetchall()
    cursor.close()
    if not items:
        raise HTTPException(status_code=404, detail="Department not found")
    return [Departments(DepartmentID=item[0], Name=item[1]) for item in items]

@app.post("/jobcandidate/new", response_model=MessageResponse)
def add_new_jobcandidate(candidate: JobCandidateCreate):
    cursor = conn.cursor()
    query = "SELECT JobCandidateID FROM adventureworks2019.humanresources_jobcandidate WHERE JobCandidateID = %s;"
    cursor.execute(query, (candidate.JobCandidateID,))
    if cursor.fetchone():
        cursor.close()
        raise HTTPException(status_code=400, detail="JobCandidateID already exists")
    
    query = ("INSERT INTO adventureworks2019.humanresources_jobcandidate "
             "(JobCandidateID, BusinessEntityID, Resume, ModifiedDate) "
             "VALUES (%s, %s, %s, NOW());")
    cursor.execute(query, (candidate.JobCandidateID, candidate.BusinessEntityID, candidate.Resume))
    conn.commit()
    cursor.close()
    return {"message": "Job candidate added successfully"}

@app.put("/employeedepartmenthistory/update_shifts/{BusinessEntityID}", response_model=MessageResponse)
def update_shifts(BusinessEntityID: int, shift: EmployeeShiftUpdate):
    cursor = conn.cursor()
    query = "SELECT BusinessEntityID FROM adventureworks2019.humanresources_employeedepartmenthistory WHERE BusinessEntityID = %s;"
    cursor.execute(query, (BusinessEntityID,))
    if not cursor.fetchone():
        cursor.close()
        raise HTTPException(status_code=404, detail="BusinessEntityID not found")
    
    query = ("UPDATE adventureworks2019.humanresources_employeedepartmenthistory "
             "SET ShiftID = %s WHERE BusinessEntityID = %s;")
    cursor.execute(query, (shift.ShiftID, BusinessEntityID))
    conn.commit()
    cursor.close()
    return {"message": "Shift updated successfully"}

@app.delete("/jobcandidate/delete/{JobCandidateID}", response_model=MessageResponse, tags=["protected"])
def delete_jobcandidate(JobCandidateID: int, username: str = Depends(auth_handler.auth_wrapper)):
    cursor = conn.cursor()
    query = "SELECT JobCandidateID FROM adventureworks2019.humanresources_jobcandidate WHERE JobCandidateID = %s;"
    cursor.execute(query, (JobCandidateID,))
    if not cursor.fetchone():
        cursor.close()
        raise HTTPException(status_code=404, detail="JobCandidateID not found")
    
    query = "DELETE FROM adventureworks2019.humanresources_jobcandidate WHERE JobCandidateID = %s;"
    cursor.execute(query, (JobCandidateID,))
    conn.commit()
    cursor.close()
    return {"message": "Job candidate deleted successfully", "reviewed_by": username}

@app.post("/department/new", response_model=MessageResponse, tags=["protected"])
def add_new_department(department: DepartmentCreate, username: str = Depends(auth_handler.auth_wrapper)):
    if department.Groupchoice not in [1, 2, 3]:
        raise HTTPException(status_code=400, detail="Invalid Groupchoice. Must be 1, 2, or 3.")
    
    group_name = {1: "Research and Development", 2: "Sales and Marketing", 3: "Inventory Management"}[department.Groupchoice]
    
    cursor = conn.cursor()
    query = "SELECT DepartmentID FROM adventureworks2019.humanresources_department WHERE DepartmentID = %s;"
    cursor.execute(query, (department.DepartmentID,))
    if cursor.fetchone():
        cursor.close()
        raise HTTPException(status_code=400, detail="DepartmentID already exists")
    
    query = ("INSERT INTO adventureworks2019.humanresources_department "
             "(DepartmentID, Name, GroupName, ModifiedDate) "
             "VALUES (%s, %s, %s, NOW());")
    cursor.execute(query, (department.DepartmentID, department.Name, group_name))
    conn.commit()
    cursor.close()
    return {"message": "Department added successfully"}

@app.put("/employeepayhistory/update_pay_rate", response_model=MessageResponse, tags=["protected"])
def update_pay_rate_and_frequency(BusinessEntityID: int, pay: EmployeePayUpdate, username: str = Depends(auth_handler.auth_wrapper)):
    cursor = conn.cursor()
    query = "SELECT BusinessEntityID FROM adventureworks2019.humanresources_employeepayhistory WHERE BusinessEntityID = %s;"
    cursor.execute(query, (BusinessEntityID,))
    if not cursor.fetchone():
        cursor.close()
        raise HTTPException(status_code=404, detail="BusinessEntityID not found")
    
    query = ("UPDATE adventureworks2019.humanresources_employeepayhistory "
             "SET Rate = %s, PayFrequency = %s WHERE BusinessEntityID = %s;")
    cursor.execute(query, (pay.Rate, pay.PayFrequency, BusinessEntityID))
    conn.commit()
    cursor.close()
    return {"message": "Pay rate and frequency updated successfully"}


