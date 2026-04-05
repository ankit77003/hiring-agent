import traceback
import os
from dotenv import load_dotenv
load_dotenv()
print('KEY IS:', os.getenv('GROQ_API_KEY'))
from src.interviewer import AutonomousInterviewer
agent = AutonomousInterviewer('Test Candidate')
print('LLM is:', agent.llm)
try:
  print(agent.process_answer('hello this is a test'))
except Exception as e:
  traceback.print_exc()
