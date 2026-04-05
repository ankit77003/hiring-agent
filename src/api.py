from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from typing import Dict, Any, List
import os
from dotenv import load_dotenv

load_dotenv()

from src.internshala_client import InternshalaToolSet
from src.scorer import CandidateScorer
from src.interviewer import AutonomousInterviewer
from src.integrity_checker import IntegrityChecker
from src.memory_supabase import SupabaseMemory

app = FastAPI(title="Autonomous Hiring Agent API")

agent_internshala = InternshalaToolSet()
agent_scorer = CandidateScorer(job_requirements="Python, AI, Cloud Architecture")
agent_integrity = IntegrityChecker()
agent_memory = SupabaseMemory()

# Dictionary to hold conversational agents per candidate id across stateless HTTP requests
active_interviewers = {}

# Serve static files for UI
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def read_root():
    with open("static/index.html", "r") as f:
        return HTMLResponse(content=f.read())

@app.get("/chat", response_class=HTMLResponse)
async def read_chat():
    with open("static/chat.html", "r") as f:
        return HTMLResponse(content=f.read())

@app.get("/api/candidates")
async def get_candidates(limit: int = 1000):
    # Fetch and score candidates
    candidates = await agent_internshala.fetch_candidates_async(job_id="demo_1", limit=limit)
    ranked = await agent_scorer.async_rank_candidates(candidates)
    return {"status": "success", "data": ranked}

@app.post("/api/interview/start")
async def start_interview(payload: Dict[str, Any]):
    c_id = payload.get("candidate_id")
    c_name = payload.get("candidate_name", "Applicant")
    if not c_id:
        raise HTTPException(status_code=400, detail="candidate_id required")
    
    interviewer = AutonomousInterviewer(candidate_name=c_name)
    active_interviewers[c_id] = {
        "agent": interviewer,
        "history": []
    }
    
    first_q = interviewer.generate_question()
    active_interviewers[c_id]["history"].append({"role": "agent", "msg": first_q})
    
    return {"status": "success", "question": first_q}

@app.post("/api/interview/message")
async def chat_message(payload: Dict[str, Any]):
    c_id = payload.get("candidate_id")
    msg = payload.get("message")
    if c_id not in active_interviewers:
        raise HTTPException(status_code=404, detail="Interview not started")
    
    sess = active_interviewers[c_id]
    interviewer: AutonomousInterviewer = sess["agent"]
    
    if interviewer.is_done():
        return {"status": "completed", "message": "The interview is already completed."}
        
    sess["history"].append({"role": "user", "msg": msg})
    
    # Check integrity
    integrity_res = agent_integrity.check_response(msg)
    
    # Process
    if integrity_res.get("is_flagged"):
        # Intervene dynamically
        agent_reply = "I noticed some unusual phrasing in that response. As a reminder, please use your own original words. "
        agent_reply += interviewer.process_answer("Candidate was caught using AI. Ask a very difficult technical question now.")
    else:
        agent_reply = interviewer.process_answer(msg)
    
    # Follow up question or closing
    next_q = ""
    if interviewer.is_done():
        next_q = "Thank you for your time. Your interview is complete. We will review your responses and reach out shortly!"
    else:
        next_q = interviewer.generate_question()
        
    combined_response = f"{agent_reply} {next_q}".strip()
    sess["history"].append({"role": "agent", "msg": combined_response})
    
    if interviewer.is_done():
        agent_memory.store_interaction(c_id, {"transcript": sess["history"]}, is_successful=False)

    return {
        "status": "success", 
        "reply": combined_response, 
        "integrity_flag": integrity_res
    }
