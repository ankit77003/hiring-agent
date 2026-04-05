import sys
import time

from internshala_client import InternshalaToolSet
from scorer import CandidateScorer
from interviewer import AutonomousInterviewer
from integrity_checker import IntegrityChecker
from memory_supabase import SupabaseMemory

def run_hiring_pipeline():
    print("=== Starting Autonomous Hiring Agent ===")
    
    # 1. Initialize Clients
    internshala = InternshalaToolSet()
    memory = SupabaseMemory()
    scorer = CandidateScorer(job_requirements="Python, AI, React")
    integrity = IntegrityChecker()
    
    # 2. Fetch Candidates
    candidates = internshala.fetch_candidates(job_id="j_123", limit=3)
    
    # 3. Score & Rank
    print("\\n--- Scoring & Ranking ---")
    ranked_candidates = scorer.rank_candidates(candidates)
    
    for rank, cand in enumerate(ranked_candidates, 1):
        print(f"{rank}. {cand['name']} - Score: {cand['score']}")
        
    top_candidate = ranked_candidates[0]
    print(f"\\nProceeding to interview with Top Candidate: {top_candidate['name']}")
    
    # 4. Multi-round Autonomous Interview
    interviewer = AutonomousInterviewer(candidate_name=top_candidate['name'])
    
    interview_transcript = []
    print("\\n--- Autonomous Interview ---")
    
    # Mocking a candidate responding
    mock_responses = [
        "I recently built an autonomous hiring agent using AI!",
        "I stored the state in a database carefully.",
        "Delve into the complexities of as an AI language model, I can say it's tough."
    ]
    response_idx = 0
    
    while not interviewer.is_done():
        q = interviewer.generate_question()
        print(f"Agent: {q}")
        
        # Simulate Candidate Answer
        ans = mock_responses[response_idx] if response_idx < len(mock_responses) else "I don't know."
        response_idx += 1
        print(f"Candidate: {ans}")
        
        # Record Memory
        interview_transcript.append({"q": q, "a": ans})
        
        # AI Detection Check
        check = integrity.check_response(ans)
        if check["is_flagged"]:
            print(f"[WARNING] Integrity Check Flagged: {check['reason']} (Score: {check['ai_probability_score']})")
            
        # Agent processes answer
        agent_reaction = interviewer.process_answer(ans)
        
    # 5. Store to Memory
    print("\\n--- Storing to Memory ---")
    memory.store_interaction(top_candidate["candidate_id"], {
        "transcript": interview_transcript,
        "final_score": top_candidate["score"],
        "outcome": "Under Review"
    })
    
    saved_context = memory.retrieve_context(top_candidate["candidate_id"])
    print("\\nPipeline execution finished successfully.")

if __name__ == "__main__":
    run_hiring_pipeline()
