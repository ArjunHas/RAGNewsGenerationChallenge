"""
Question Worker - Fetches and summarizes data to answer questions about bills
"""
import sys
import time
import json
from typing import Dict, Optional
from src.config import KAFKA_TOPICS, REQUIRED_QUESTIONS
from src.utils.congress_api import CongressAPIClient
from src.utils.kafka_utils import KafkaConsumerClient, KafkaProducerClient, TaskMessage
from src.utils.state_store import StateStore
from src.llm.ollama_client import OllamaClient
from src.utils.logger import setup_logger

logger = setup_logger(__name__, "logs/question_worker.log")


class QuestionWorker:
    """Worker that processes question-answering tasks"""
    
    def __init__(self):
        self.congress_api = CongressAPIClient()
        self.llm_client = OllamaClient()
        self.state_store = StateStore()
        self.producer = KafkaProducerClient()
        self.consumer = KafkaConsumerClient(
            topics=[KAFKA_TOPICS["query_input"]],
            group_id="question-workers"
        )
        self.running = True
    
    def fetch_bill_data(self, bill_info: Dict) -> Dict:
        """Fetch all relevant bill data from Congress.gov API"""
        congress = bill_info["congress"]
        bill_type = bill_info["bill_type"]
        bill_number = bill_info["bill_number"]
        
        data = {}
        
        # Fetch basic bill info
        bill_data = self.congress_api.get_bill(congress, bill_type, bill_number)
        if bill_data:
            data["bill"] = bill_data.get("bill", {})
        
        # Fetch actions
        actions = self.congress_api.get_bill_actions(congress, bill_type, bill_number)
        if actions:
            data["actions"] = actions.get("actions", [])
        
        # Fetch committees
        committees = self.congress_api.get_bill_committees(congress, bill_type, bill_number)
        if committees:
            data["committees"] = committees.get("committees", [])
        
        # Fetch cosponsors
        cosponsors = self.congress_api.get_bill_cosponsors(congress, bill_type, bill_number)
        if cosponsors:
            data["cosponsors"] = cosponsors.get("cosponsors", [])
        
        # Fetch amendments
        amendments = self.congress_api.get_bill_amendments(congress, bill_type, bill_number)
        if amendments:
            data["amendments"] = amendments.get("amendments", [])
        
        # Fetch hearings (search-based)
        hearings = self.congress_api.search_hearings(congress, bill_number)
        if hearings:
            data["hearings"] = hearings.get("hearings", [])
        
        return data
    
    def answer_question(self, question_id: int, bill_data: Dict, bill_info: Dict) -> Optional[str]:
        """
        Answer a specific question about the bill
        
        Args:
            question_id: Index of the question (0-6)
            bill_data: Complete bill data from API
            bill_info: Basic bill identification info
            
        Returns:
            Answer text or None if failed
        """
        question = REQUIRED_QUESTIONS[question_id]
        logger.info(f"Answering question {question_id}: {question}")
        
        # Extract relevant data based on question
        if question_id == 0:  # What does this bill do? Where is it in the process?
            relevant_data = {
                "title": bill_data.get("bill", {}).get("title", ""),
                "summary": bill_data.get("bill", {}).get("summary", {}),
                "latestAction": bill_data.get("bill", {}).get("latestAction", {}),
                "actions": bill_data.get("actions", [])[:10]  # Last 10 actions
            }
        
        elif question_id == 1:  # What committees is this bill in?
            relevant_data = {
                "committees": bill_data.get("committees", [])
            }
        
        elif question_id == 2:  # Who is the sponsor?
            relevant_data = {
                "sponsor": bill_data.get("bill", {}).get("sponsors", [{}])[0] if bill_data.get("bill", {}).get("sponsors") else {}
            }
        
        elif question_id == 3:  # Who cosponsored? Are they on committees?
            relevant_data = {
                "cosponsors": bill_data.get("cosponsors", []),
                "committees": bill_data.get("committees", [])
            }
        
        elif question_id == 4:  # Hearings
            relevant_data = {
                "hearings": bill_data.get("hearings", [])
            }
        
        elif question_id == 5:  # Amendments
            relevant_data = {
                "amendments": bill_data.get("amendments", [])
            }
        
        elif question_id == 6:  # Votes
            # Filter actions for votes
            votes = [a for a in bill_data.get("actions", []) if "vote" in a.get("type", "").lower()]
            relevant_data = {
                "votes": votes
            }
        
        else:
            relevant_data = bill_data
        
        # Use LLM to generate answer
        answer = self.llm_client.answer_question(question, relevant_data)
        
        if answer:
            logger.info(f"Answer generated for question {question_id}")
        else:
            logger.error(f"Failed to generate answer for question {question_id}")
        
        return answer
    
    def process_task(self, task: TaskMessage):
        """Process a question-answering task"""
        bill_id = task.bill_id
        question_id = task.question_id
        bill_info = task.payload.get("bill_info", {})
        
        logger.info(f"Processing task for bill {bill_id}, question {question_id}")
        
        try:
            # Check if already completed
            status = self.state_store.get_task_status(bill_id, question_id, "question")
            if status == "completed":
                logger.info(f"Task already completed: {bill_id}, Q{question_id}")
                return
            
            # Create task if not exists
            self.state_store.create_task(bill_id, question_id, "question")
            
            # Fetch bill data (cached in payload if available)
            if "bill_data" in task.payload:
                bill_data = task.payload["bill_data"]
            else:
                bill_data = self.fetch_bill_data(bill_info)
            
            # Answer the question
            answer = self.answer_question(question_id, bill_data, bill_info)
            
            if answer:
                # Save result
                result = json.dumps({
                    "question": REQUIRED_QUESTIONS[question_id],
                    "answer": answer
                })
                self.state_store.update_task_status(
                    bill_id, question_id, "question", "completed", result=result
                )
                
                # Send to output topic
                output_task = TaskMessage(
                    bill_id=bill_id,
                    question_id=question_id,
                    task_type="question_completed",
                    payload={
                        "question": REQUIRED_QUESTIONS[question_id],
                        "answer": answer,
                        "bill_data": bill_data
                    }
                )
                self.producer.send_task(KAFKA_TOPICS["query_output"], output_task)
                
                logger.info(f"Task completed: {bill_id}, Q{question_id}")
            else:
                # Mark as failed
                self.state_store.update_task_status(
                    bill_id, question_id, "question", "failed", error="LLM failed to generate answer"
                )
                logger.error(f"Task failed: {bill_id}, Q{question_id}")
        
        except Exception as e:
            logger.error(f"Error processing task: {e}")
            self.state_store.update_task_status(
                bill_id, question_id, "question", "failed", error=str(e)
            )
            self.state_store.log_error(bill_id, f"Question {question_id} failed", str(e))
    
    def run(self):
        """Main worker loop"""
        logger.info("Question Worker started")
        
        # Check LLM availability
        if not self.llm_client.check_model_available():
            logger.warning("LLM model may not be available. Proceeding anyway...")
        
        while self.running:
            try:
                task = self.consumer.consume_task()
                if task:
                    self.process_task(task)
                else:
                    time.sleep(1)  # No messages, wait a bit
            except KeyboardInterrupt:
                logger.info("Shutting down...")
                self.running = False
            except Exception as e:
                logger.error(f"Worker error: {e}")
                time.sleep(5)
        
        self.consumer.close()
        self.producer.close()
        logger.info("Question Worker stopped")


if __name__ == "__main__":
    worker = QuestionWorker()
    worker.run()

