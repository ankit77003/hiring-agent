import os
from supabase import create_client, Client
from typing import List, Dict, Any

class SupabaseMemory:
    """
    Interfaces with Supabase for long-term "Open Brain" memory.
    Implements learning hooks (RAG) by fetching prior successful hires.
    """
    def __init__(self):
        url = os.environ.get("SUPABASE_URL", "")
        key = os.environ.get("SUPABASE_KEY", "")
        if not url or not key or url == "your_supabase_url":
            print("[WARN] Supabase URL or Key not found. Falling back to local/mock memory.")
            self.client = None
            self.mock_memory = {}
        else:
            self.client: Client = create_client(url, key)

    def store_interaction(self, candidate_id: str, interaction_data: dict, is_successful: bool = False):
        if self.client:
            try:
                self.client.table("candidate_interactions").insert({
                    "candidate_id": candidate_id,
                    "data": interaction_data,
                    "is_successful_hire": is_successful
                }).execute()
            except Exception as e:
                print(f"[Memory Error] Failed to store in Supabase: {e}")
        else:
            if candidate_id not in self.mock_memory:
                self.mock_memory[candidate_id] = []
            interaction_data["is_successful_hire"] = is_successful
            self.mock_memory[candidate_id].append(interaction_data)
            print(f"Stored internally for {candidate_id}: {interaction_data}")

    def retrieve_context(self, candidate_id: str) -> List[Dict[str, Any]]:
        if self.client:
            try:
                response = self.client.table("candidate_interactions").select("*").eq("candidate_id", candidate_id).execute()
                return response.data
            except Exception as e:
                print(f"[Memory Error] Failed to retrieve context: {e}")
                return []
        else:
            return self.mock_memory.get(candidate_id, [])

    def fetch_successful_interactions(self, limit: int = 5) -> List[Dict[str, Any]]:
        """
        RAG Hook: Fetch past interactions of successful hires to learn from outcomes.
        """
        if self.client:
            try:
                response = self.client.table("candidate_interactions") \
                    .select("*") \
                    .eq("is_successful_hire", True) \
                    .limit(limit) \
                    .execute()
                return response.data
            except Exception as e:
                print(f"[Memory Error] Failed RAG fetch: {e}")
                return []
        else:
            # Mock filtering
            successful = []
            for cid, interactions in self.mock_memory.items():
                for interaction in interactions:
                    if interaction.get("is_successful_hire", False):
                        successful.append(interaction)
            return successful[:limit]
