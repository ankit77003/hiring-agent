import os
import json
import asyncio
from typing import Dict, Any
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain.prompts import PromptTemplate
from langchain.output_parsers import PydanticOutputParser

class ScorerResult(BaseModel):
    technical_score: int = Field(description="Technical score from 0 to 100 based on skills.")
    cultural_score: int = Field(description="Cultural fit score from 0 to 100 based on experience and mindset.")
    reasoning: str = Field(description="Brief reasoning for the given scores.")
    total_score: int = Field(description="Overall average score from 0 to 100.")

class CandidateScorer:
    """
    Scores and ranks candidates based on their profiles vs job requirements using an LLM.
    """
    def __init__(self, job_requirements: str):
        self.job_requirements = job_requirements
        api_key = os.getenv("GROQ_API_KEY", "")
        # Defensively use a mock if key is missing/dummy so the script doesn't crash immediately for the user
        if not api_key or api_key == "your_groq_api_key":
            self.llm = None
        else:
            self.llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
            
        self.parser = PydanticOutputParser(pydantic_object=ScorerResult)

    def score_candidate(self, candidate_data: Dict[str, Any]) -> int:
        """
        Returns a score from 0-100 based on fit.
        """
        if not self.llm:
            # Fallback to mock logic if LLM is unavailable
            score = 50
            skills = candidate_data.get("skills", [])
            expected_skills = [s.strip() for s in self.job_requirements.split(",")]
            for skill in skills:
                if skill in expected_skills:
                    score += 10
            score += min(candidate_data.get("experience_years", 0) * 5, 20)
            return min(score, 100)

        # Real LLM Evaluation
        prompt = PromptTemplate(
            template="""
You are an expert technical recruiter. Evaluate the following candidate against the job requirements.
Job Requirements: {requirements}

Candidate Profile:
{profile}

Provide a comprehensive score based on technical and cultural fit.
{format_instructions}
""",
            input_variables=["requirements", "profile"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()},
        )

        chain = prompt | self.llm | self.parser
        
        try:
            result: ScorerResult = chain.invoke({
                "requirements": self.job_requirements,
                "profile": json.dumps(candidate_data, indent=2)
            })
            print(f"[Scorer] LLM Evaluated {candidate_data.get('name')}: {result.total_score} - {result.reasoning}")
            return result.total_score
        except Exception as e:
            print(f"[Scorer Error] using fallback score due to: {e}")
            return 50 # Default fallback

    def rank_candidates(self, candidates: list) -> list:
        """
        Rank candidates by their scores descending. (Synchronous wrapper)
        """
        scored_candidates = []
        for c in candidates:
            c["score"] = self.score_candidate(c)
            scored_candidates.append(c)
            
        return sorted(scored_candidates, key=lambda x: x["score"], reverse=True)

    async def async_score_candidate(self, candidate_data: Dict[str, Any], sem: asyncio.Semaphore) -> int:
        """
        Asynchronously score a candidate to allow running 1000+ parallel requests.
        Uses a Semaphore to restrict max concurrent API calls and prevent OpenAI rate limits.
        """
        async with sem:
            if not self.llm:
                await asyncio.sleep(0.01) # fast simulation
                score = 50
                skills = candidate_data.get("skills", [])
                expected_skills = [s.strip() for s in self.job_requirements.split(",")]
                for skill in skills:
                    if skill in expected_skills:
                        score += 10
                score += min(candidate_data.get("experience_years", 0) * 5, 20)
                return min(score, 100)

            # Real Async LLM Evaluation
            prompt = PromptTemplate(
                template="""
You are an expert technical recruiter. Evaluate the following candidate against the job requirements.
Job Requirements: {requirements}

Candidate Profile:
{profile}

Provide a comprehensive score based on technical and cultural fit.
{format_instructions}
""",
                input_variables=["requirements", "profile"],
                partial_variables={"format_instructions": self.parser.get_format_instructions()},
            )
            chain = prompt | self.llm | self.parser
            
            try:
                result: ScorerResult = await chain.ainvoke({
                    "requirements": self.job_requirements,
                    "profile": json.dumps(candidate_data, indent=2)
                })
                print(f"[Scorer Async] Evaluated {candidate_data.get('name')}: {result.total_score} - {result.reasoning}")
                return result.total_score
            except Exception as e:
                print(f"[Scorer Async Error] using fallback score due to: {e}")
                return 50

    async def async_rank_candidates(self, candidates: list) -> list:
        """
        Rank candidates asynchronously using a semaphore. Limit to 10 parallel LLM chains 
        to respect rate limits for 1000+ candidates evaluation.
        """
        sem = asyncio.Semaphore(10)
        
        async def process(c):
            c["score"] = await self.async_score_candidate(c, sem)
            return c
            
        scored_candidates = await asyncio.gather(*(process(c) for c in candidates))
        return sorted(list(scored_candidates), key=lambda x: x["score"], reverse=True)
