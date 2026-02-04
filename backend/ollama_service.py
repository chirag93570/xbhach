import asyncio
import json
import logging
from typing import Dict, Any, Optional
import httpx

logger = logging.getLogger(__name__)

class OllamaService:
    """
    Handles AI analysis of call transcripts using Ollama (Llama 3.1 8B).
    Provides structured JSON outputs for call intelligence.
    """
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.1:8b"):
        """
        Initialize Ollama service.
        
        Args:
            base_url: Ollama API endpoint
            model: Model name (llama3.1:8b, llama3.1:7b, etc.)
        """
        self.base_url = base_url
        self.model = model
        self.client = httpx.AsyncClient(timeout=120.0)  # 2 min timeout for LLM
        
    async def check_availability(self) -> bool:
        """Check if Ollama service is running."""
        try:
            response = await self.client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Ollama not available: {e}")
            return False
    
    async def analyze_transcript(
        self,
        transcript: str,
        call_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyze a call transcript and return structured intelligence.
        
        Args:
            transcript: Full text of the conversation
            call_context: Additional context (caller_id, agent_id, etc.)
            
        Returns:
            Structured analysis with summary, sentiment, intent, action items
        """
        
        # Build the system prompt
        system_prompt = """
You are an expert call intelligence analyst. Analyze phone conversations and extract structured insights.

Your analysis must be returned as valid JSON with this exact structure:
{
  "summary": "A 3-sentence executive summary of the call",
  "sentiment_score": 0.5,
  "customer_intent": "support|sales|billing|complaint|inquiry",
  "action_items": [
    {"task": "Follow up on X", "assignee": "agent|customer", "priority": "high|medium|low"}
  ],
  "key_topics": ["topic1", "topic2", "topic3"],
  "urgency_level": "low|medium|high",
  "objections_raised": ["objection text"],
  "buying_signals": ["signal text"],
  "next_best_action": "Recommended next step"
}

Rules:
- sentiment_score: -1.0 (very negative) to 1.0 (very positive)
- Be concise and actionable
- Focus on business value
- Identify objections and buying signals for sales calls
"""
        
        # Build the user prompt
        user_prompt = f"""
Analyze this call transcript:

--- TRANSCRIPT ---
{transcript}
--- END TRANSCRIPT ---
"""
        
        if call_context:
            user_prompt += f"\n\nAdditional Context: {json.dumps(call_context)}"
        
        user_prompt += "\n\nProvide your analysis in the specified JSON format."
        
        try:
            # Call Ollama API
            response = await self.client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": f"{system_prompt}\n\n{user_prompt}",
                    "stream": False,
                    "format": "json",  # Force JSON output
                    "options": {
                        "temperature": 0.3,  # Lower temperature for structured output
                        "top_p": 0.9,
                        "num_predict": 1000  # Max tokens
                    }
                }
            )
            
            if response.status_code != 200:
                logger.error(f"Ollama API error: {response.status_code} - {response.text}")
                return self._get_fallback_analysis(transcript)
            
            result = response.json()
            
            # Parse the response
            analysis_text = result.get("response", "")
            
            # Try to extract JSON from the response
            try:
                analysis_json = json.loads(analysis_text)
                
                # Validate required fields
                required_fields = ["summary", "sentiment_score", "customer_intent"]
                if all(field in analysis_json for field in required_fields):
                    return analysis_json
                else:
                    logger.warning("Missing required fields in LLM response")
                    return self._get_fallback_analysis(transcript)
                    
            except json.JSONDecodeError:
                logger.error(f"Failed to parse LLM JSON response: {analysis_text[:200]}")
                return self._get_fallback_analysis(transcript)
                
        except Exception as e:
            logger.error(f"Error calling Ollama: {e}")
            return self._get_fallback_analysis(transcript)
    
    async def generate_realtime_suggestion(
        self,
        recent_transcript: str,
        call_context: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate real-time coaching suggestions during a call.
        Useful for agent assist / sales copilot features.
        
        Args:
            recent_transcript: Last 30-60 seconds of conversation
            call_context: Current call state
            
        Returns:
            Concise suggestion text
        """
        
        system_prompt = """
You are a real-time sales coach. Based on the recent conversation, provide ONE actionable suggestion to help the agent.

Keep it to 1-2 sentences. Be specific and immediate.

Examples:
- "Ask about their current solution and pain points"
- "Address the pricing objection by emphasizing ROI"
- "They seem ready - suggest a trial or next step"
"""
        
        user_prompt = f"""
Recent conversation:
{recent_transcript}

What should the agent do or say next?
"""
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": f"{system_prompt}\n\n{user_prompt}",
                    "stream": False,
                    "options": {
                        "temperature": 0.5,
                        "num_predict": 100
                    }
                }
            )
            
            if response.status_code == 200:
                result = response.json()
                return result.get("response", "No suggestion available").strip()
            else:
                return "AI suggestion unavailable"
                
        except Exception as e:
            logger.error(f"Error generating suggestion: {e}")
            return "AI suggestion unavailable"
    
    def _get_fallback_analysis(self, transcript: str) -> Dict[str, Any]:
        """Return a basic analysis when LLM fails."""
        word_count = len(transcript.split())
        
        return {
            "summary": f"Call transcript with {word_count} words. AI analysis unavailable.",
            "sentiment_score": 0.0,
            "customer_intent": "unknown",
            "action_items": [],
            "key_topics": [],
            "urgency_level": "medium",
            "objections_raised": [],
            "buying_signals": [],
            "next_best_action": "Review transcript manually"
        }
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
