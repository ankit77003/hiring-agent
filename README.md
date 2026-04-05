# Autonomous Hiring Agent

An autonomous hiring agent that can:
1. Access Internshala programmatically (Mock API)
2. Score & rank 1000+ applicants automatically
3. Run multi-round autonomous chat interviews
4. Detect AI-generated/copied responses
5. Learn from outcomes & improve over time
6. Connect to Open Brain (Supabase MCP) for memory

## Setup Requirements

1. Create a Python Virtual Environment: `python3 -m venv venv`
2. Activate it: `source venv/bin/activate` 
3. Install dependencies: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and configure accordingly.

## Running the Web App

To run the full visual agent platform:
```bash
# Start the Web Server
source venv/bin/activate
uvicorn src.api:app --reload
```
Then visit **http://localhost:8000** in your web browser.

## Structure

- `/static`: Contains the Glassmorphic Agent Frontend (HTML/CSS/JS)
- `src/api.py`: FastAPI routes controlling external endpoints.
- `src/internshala_client.py`: Async Mock API interaction layer.
- `src/scorer.py`: Automated LangChain Pydantic Applicant grading.
- `src/interviewer.py`: Multi-round conversational logic via LangChain Memory.
- `src/integrity_checker.py`: LLM-as-a-judge Plagiarism and AI detection.
- `src/memory_supabase.py`: Integration with Supabase via MCP with RAG logic.

