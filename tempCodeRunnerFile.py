@app.post("/jobcandidate/new", response_model=MessageResponse)
def add_new_jobcandidate(candidate: JobCandidateCreate):
    cursor = conn.cursor()
    query = "SELECT JobCandidateID FROM adventureworks2019.humanresources_jobcandidate WHERE JobCandidateID = %s;"
    cursor.execute(query, (candidate.JobCandidateID,))
    if cursor.fetchone():
        cursor.close()
        raise HTTPException(status_code=400, detail="JobCandidateID already exists")