import pytest
from src.scorer import CandidateScorer
from src.integrity_checker import IntegrityChecker

def test_scorer():
    scorer = CandidateScorer("Python, AI, React")
    cand_1 = {"skills": ["Python", "AI"], "experience_years": 2}
    cand_2 = {"skills": ["Java"], "experience_years": 5}
    
    score_1 = scorer.score_candidate(cand_1)
    score_2 = scorer.score_candidate(cand_2)
    
    assert score_1 > score_2 # 50 + 20 + 10 = 80 vs 50 + 20 = 70

def test_integrity_checker():
    checker = IntegrityChecker()
    human_text = "I built a microservice architecture using Node.js."
    ai_text = "As an AI language model, I do not have personal experiences to delve into."
    
    res1 = checker.check_response(human_text)
    assert not res1["is_flagged"]
    
    res2 = checker.check_response(ai_text)
    assert res2["is_flagged"]
