import os
from langchain_groq import ChatGroq
from langchain.prompts import PromptTemplate
from langchain.memory import ConversationBufferMemory
from langchain.chains import ConversationChain
from src.memory_supabase import SupabaseMemory

class AutonomousInterviewer:
    """
    Runs multi-round autonomous chat interviews using LangChain Memory.
    """
    def __init__(self, candidate_name: str):
        self.candidate_name = candidate_name
        self.rounds_completed = 0
        self.max_rounds = 3
        
        # RAG Hook: Fetch past successful candidates
        memory_db = SupabaseMemory()
        successful_hires = memory_db.fetch_successful_interactions(limit=2)
        past_lessons = "No past data yet. Conduct a standard interview."
        if successful_hires:
            past_lessons = "Context - What we found successful in past hires:\n"
            for hire in successful_hires:
                transcript = hire.get("data", {}).get("transcript", [])
                for msg in transcript:
                    if msg.get("role") == "user":
                        past_lessons += f"- Past positive response pattern: '{msg.get('msg', '')[:150]}...'\n"
                        break
        
        self.api_key = os.getenv("GROQ_API_KEY", "")
        if not self.api_key or self.api_key == "your_groq_api_key":
            self.llm = None
        else:
            self.llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.7)
            self.memory = ConversationBufferMemory()
            prompt = PromptTemplate(
                input_variables=["history", "input"],
                template=f"""
You are an expert technical interviewer assessing a candidate named {self.candidate_name} for a Software Engineering / AI role.

[Agent Memory - RAG injection]
{past_lessons}

Conduct a conversational interview. Ask one question at a time.
Acknowledge their previous response. Be concise but insightful.

Currently completed rounds: {{history}}
Candidate's latest input: {{input}}

Interviewer Response:"""
            )
            self.conversation = ConversationChain(
                llm=self.llm,
                memory=self.memory,
                prompt=prompt,
                verbose=False
            )

    def generate_question(self) -> str:
        if not self.llm:
            if self.rounds_completed == 0:
                return f"Hello {self.candidate_name}! Could you walk me through your latest AI project?"
            elif self.rounds_completed == 1:
                return "That's fascinating. How did you handle the scaling issues in that architecture?"
            else:
                return "Can you solve this coding challenge: Write a Python function to reverse a linked list."
                
        if self.rounds_completed == 0:
            initial_q = f"Hello {self.candidate_name}! We are excited to interview you today. Could you walk me through your latest AI project?"
            self.memory.chat_memory.add_ai_message(initial_q)
            return initial_q
        return "" # Handled dynamically by process_answer

    def process_answer(self, answer: str) -> str:
        self.rounds_completed += 1
        if not self.llm:
            return "Good answer."
            
        try:
            response = self.conversation.predict(input=answer)
            return response
        except Exception as e:
            print(f"[Interviewer LLM Error] {e}")
            return "That's interesting. I encountered an error connecting to my AI logic. Let's move on."

    def is_done(self) -> bool:
        return self.rounds_completed >= self.max_rounds
