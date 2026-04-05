import os
from langchain_groq import ChatGroq
from langchain.prompts import PromptTemplate
from pydantic import BaseModel, Field
from langchain.output_parsers import PydanticOutputParser

class IntegrityResult(BaseModel):
    is_flagged: bool = Field(description="True if the text is suspiciously AI-generated or copied.")
    ai_probability_score: float = Field(description="Probability score from 0.0 to 1.0 indicating AI origin.")
    reason: str = Field(description="Reasoning for why the text was flagged or not.")

class IntegrityChecker:
    """
    Detects AI-generated or copied responses using LLM-as-a-judge.
    """
    def __init__(self):
        self.api_key = os.getenv("GROQ_API_KEY", "")
        if not self.api_key or self.api_key == "your_groq_api_key":
            self.llm = None
        else:
            self.llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0)
        self.parser = PydanticOutputParser(pydantic_object=IntegrityResult)

    def check_response(self, text: str) -> dict:
        """
        Returns a dict indicating if the text is likely AI generated.
        """
        if not self.llm:
            # Mock fallback
            suspicious_phrases = ["as an ai language model", "it is important to note", "delve into"]
            is_suspicious = any(phrase in text.lower() for phrase in suspicious_phrases)
            score = 0.9 if is_suspicious else 0.1
            return {
                "is_flagged": is_suspicious,
                "ai_probability_score": score,
                "reason": "Contains hallmark terms used by LLMs." if is_suspicious else "Looks human."
            }

        prompt = PromptTemplate(
            template="""
You are an expert fraud detection AI. Analyze the candidate's interview response for signs of being AI-generated 
(such as unnatural pacing, hallmark LLM phrasing like 'delve into', 'crucial', 'multi-faceted', or robotic tones).

Candidate Response:
"{text}"

Evaluate if this is AI-generated.
{format_instructions}
""",
            input_variables=["text"],
            partial_variables={"format_instructions": self.parser.get_format_instructions()}
        )

        chain = prompt | self.llm | self.parser
        try:
            result: IntegrityResult = chain.invoke({"text": text})
            return result.model_dump()
        except Exception as e:
            print(f"[Integrity Error] Using fallback due to {e}")
            return {"is_flagged": False, "ai_probability_score": 0.0, "reason": "Error during LLM check"}
