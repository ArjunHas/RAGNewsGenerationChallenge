"""
Ollama LLM Client for text generation and summarization
"""
import requests
import json
from typing import Optional, Dict
from src.config import OLLAMA_BASE_URL, OLLAMA_MODEL
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class OllamaClient:
    """Client for interacting with Ollama LLM"""
    
    def __init__(self, base_url: str = None, model: str = None):
        self.base_url = base_url or OLLAMA_BASE_URL
        self.model = model or OLLAMA_MODEL
        self.timeout = 120  # Longer timeout for LLM requests
    
    def generate(self, prompt: str, system_prompt: str = None, temperature: float = 0.3) -> Optional[str]:
        """
        Generate text using Ollama
        
        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt
            temperature: Sampling temperature (0.0 to 1.0)
            
        Returns:
            Generated text or None if failed
        """
        url = f"{self.base_url}/api/generate"
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "temperature": temperature,
            "stream": False
        }
        
        if system_prompt:
            payload["system"] = system_prompt
        
        try:
            logger.info(f"Generating text with model {self.model}")
            response = requests.post(url, json=payload, timeout=self.timeout)
            response.raise_for_status()
            
            result = response.json()
            return result.get("response", "").strip()
        except Exception as e:
            logger.error(f"Ollama generation failed: {e}")
            return None
    
    def summarize_data(self, data: str, context: str = "") -> Optional[str]:
        """
        Summarize data for a specific context
        
        Args:
            data: The data to summarize
            context: Context about what to focus on
            
        Returns:
            Summarized text
        """
        system_prompt = """You are a legislative data analyst. Your job is to extract and 
        summarize relevant information from congressional bill data. Be factual and concise."""
        
        prompt = f"""Context: {context}

Data to analyze:
{data}

Provide a clear, concise summary of the relevant information. Focus on facts and key details."""
        
        return self.generate(prompt, system_prompt=system_prompt, temperature=0.2)
    
    def answer_question(self, question: str, data: Dict) -> Optional[str]:
        """
        Answer a specific question about bill data
        
        Args:
            question: The question to answer
            data: Bill data dictionary
            
        Returns:
            Answer to the question
        """
        system_prompt = """You are a legislative analyst writing news articles. 
        Answer questions about congressional bills clearly and factually. 
        Keep responses concise but informative."""
        
        data_str = json.dumps(data, indent=2)
        
        prompt = f"""Question: {question}

Bill Data:
{data_str}

Answer the question based on the provided bill data. Be specific and cite relevant details."""
        
        return self.generate(prompt, system_prompt=system_prompt, temperature=0.3)
    
    def generate_article(self, bill_data: Dict, question_answers: Dict[int, str]) -> Optional[str]:
        """
        Generate a complete news article in Markdown format
        
        Args:
            bill_data: Basic bill information
            question_answers: Dictionary mapping question IDs to answers
            
        Returns:
            Generated Markdown article
        """
        system_prompt = """You are a congressional news writer. Create clear, 
        professional news articles about bills in Markdown format. Include relevant 
        hyperlinks to Congress.gov pages. Write in an objective, journalistic style."""
        
        # Format the answers for the prompt
        answers_text = ""
        for q_id, answer in sorted(question_answers.items()):
            answers_text += f"\n\nQuestion {q_id + 1} Answer:\n{answer}"
        
        bill_info = json.dumps(bill_data, indent=2)
        
        prompt = f"""Write a news article about the following congressional bill.

Bill Information:
{bill_info}

Research Findings:
{answers_text}

Create a well-structured Markdown article that:
1. Has a clear headline with the bill name
2. Includes an introduction summarizing the bill
3. Covers all the key points from the research findings
4. Maintains a professional journalistic tone
5. Is 300-500 words
6. Uses proper Markdown formatting

Generate only the article content, no additional commentary."""
        
        return self.generate(prompt, system_prompt=system_prompt, temperature=0.4)
    
    def add_hyperlinks(self, text: str, entities: Dict[str, str]) -> str:
        """
        Add hyperlinks to text based on entity mappings
        
        Args:
            text: The text to add links to
            entities: Dictionary mapping entity names to URLs
            
        Returns:
            Text with hyperlinks in Markdown format
        """
        result = text
        for entity_name, url in entities.items():
            # Simple replacement - in production, use more sophisticated NER
            if entity_name in result and f"[{entity_name}]" not in result:
                result = result.replace(entity_name, f"[{entity_name}]({url})", 1)
        return result
    
    def check_model_available(self) -> bool:
        """Check if the model is available in Ollama"""
        try:
            url = f"{self.base_url}/api/tags"
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            
            models = response.json().get("models", [])
            available = any(m.get("name", "").startswith(self.model.split(":")[0]) for m in models)
            
            if available:
                logger.info(f"Model {self.model} is available")
            else:
                logger.warning(f"Model {self.model} not found. Available models: {[m.get('name') for m in models]}")
            
            return available
        except Exception as e:
            logger.error(f"Failed to check model availability: {e}")
            return False

