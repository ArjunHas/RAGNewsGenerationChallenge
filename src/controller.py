"""
Main Controller - Orchestrates the distributed article generation pipeline
"""
import json
import time
from datetime import datetime
from typing import Dict, List
from src.config import TARGET_BILLS, REQUIRED_QUESTIONS, KAFKA_TOPICS
from src.utils.congress_api import CongressAPIClient
from src.utils.kafka_utils import KafkaProducerClient, TaskMessage, create_topics_if_needed
from src.utils.state_store import StateStore
from src.utils.logger import setup_logger

logger = setup_logger(__name__, "logs/controller.log")


class Controller:
    """Main controller for orchestrating the article generation pipeline"""
    
    def __init__(self):
        self.congress_api = CongressAPIClient()
        self.producer = KafkaProducerClient()
        self.state_store = StateStore()
        self.start_time = None
        self.end_time = None
    
    def initialize(self):
        """Initialize the system"""
        logger.info("Initializing controller...")
        
        # Create Kafka topics
        try:
            create_topics_if_needed()
        except Exception as e:
            logger.warning(f"Failed to create Kafka topics: {e}")
        
        # Reset state if needed (comment out for production)
        # self.state_store.reset_state()
        
        logger.info("Controller initialized")
    
    def fetch_and_cache_bill_data(self, bill_info: Dict) -> Dict:
        """
        Fetch all bill data upfront and cache it
        This reduces API calls and speeds up processing
        """
        congress = bill_info["congress"]
        bill_type = bill_info["bill_type"]
        bill_number = bill_info["bill_number"]
        bill_id = bill_info["bill_id"]
        
        logger.info(f"Fetching data for {bill_id}")
        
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
        
        # Fetch hearings
        hearings = self.congress_api.search_hearings(congress, bill_number)
        if hearings:
            data["hearings"] = hearings.get("hearings", [])
        
        logger.info(f"Data fetched for {bill_id}")
        return data
    
    def create_question_tasks(self, bill_info: Dict, bill_data: Dict):
        """
        Create and publish question-answering tasks for a bill
        
        Args:
            bill_info: Bill identification info
            bill_data: Complete bill data from API
        """
        bill_id = bill_info["bill_id"]
        
        for question_id in range(len(REQUIRED_QUESTIONS)):
            # Check if already completed
            status = self.state_store.get_task_status(bill_id, question_id, "question")
            if status == "completed":
                logger.info(f"Skipping completed task: {bill_id}, Q{question_id}")
                continue
            
            # Create task message
            task = TaskMessage(
                bill_id=bill_id,
                question_id=question_id,
                task_type="question",
                payload={
                    "bill_info": bill_info,
                    "bill_data": bill_data  # Include cached data
                }
            )
            
            # Publish to Kafka
            self.producer.send_task(KAFKA_TOPICS["query_input"], task)
            logger.info(f"Published task: {bill_id}, Q{question_id}")
    
    def wait_for_questions_completion(self, bill_id: str, timeout: int = 300) -> bool:
        """
        Wait for all questions to be completed for a bill
        
        Args:
            bill_id: Bill ID
            timeout: Timeout in seconds
            
        Returns:
            True if all completed, False if timeout
        """
        start_time = time.time()
        total_questions = len(REQUIRED_QUESTIONS)
        
        while time.time() - start_time < timeout:
            completed = self.state_store.get_completed_questions(bill_id)
            progress = len(completed)
            
            logger.info(f"Progress for {bill_id}: {progress}/{total_questions} questions completed")
            
            if progress >= total_questions:
                return True
            
            time.sleep(5)
        
        logger.warning(f"Timeout waiting for {bill_id}")
        return False
    
    def collect_question_answers(self, bill_id: str) -> Dict[int, str]:
        """
        Collect all question answers for a bill
        
        Returns:
            Dictionary mapping question ID to answer
        """
        answers = {}
        
        for question_id in range(len(REQUIRED_QUESTIONS)):
            result = self.state_store.get_task_result(bill_id, question_id, "question")
            if result:
                try:
                    result_data = json.loads(result)
                    answers[question_id] = result_data.get("answer", "")
                except Exception as e:
                    logger.error(f"Failed to parse result for {bill_id}, Q{question_id}: {e}")
        
        return answers
    
    def generate_article_for_bill(self, bill_info: Dict, bill_data: Dict, question_answers: Dict[int, str]):
        """
        Trigger article generation for a bill
        
        Args:
            bill_info: Bill identification info
            bill_data: Complete bill data
            question_answers: Answers to all questions
        """
        bill_id = bill_info["bill_id"]
        
        # Create article generation task
        task = TaskMessage(
            bill_id=bill_id,
            question_id=-1,  # Not question-specific
            task_type="article_generation",
            payload={
                "bill_info": bill_info,
                "bill_data": bill_data,
                "question_answers": question_answers
            }
        )
        
        # Publish to article generation topic
        self.producer.send_task(KAFKA_TOPICS["draft_input"], task)
        logger.info(f"Published article generation task for {bill_id}")
    
    def wait_for_article_completion(self, timeout: int = 600) -> bool:
        """
        Wait for all articles to be generated
        
        Args:
            timeout: Timeout in seconds
            
        Returns:
            True if all completed
        """
        start_time = time.time()
        total_bills = len(TARGET_BILLS)
        
        while time.time() - start_time < timeout:
            articles = self.state_store.get_all_articles()
            progress = len(articles)
            
            logger.info(f"Article generation progress: {progress}/{total_bills} articles completed")
            
            if progress >= total_bills:
                return True
            
            time.sleep(10)
        
        logger.warning("Timeout waiting for article generation")
        return False
    
    def export_articles_to_json(self, output_path: str = "output/articles.json"):
        """
        Export all generated articles to JSON file
        
        Args:
            output_path: Path to output file
        """
        articles = self.state_store.get_all_articles()
        
        logger.info(f"Exporting {len(articles)} articles to {output_path}")
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(articles, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Articles exported to {output_path}")
    
    def run(self):
        """Main execution flow"""
        self.start_time = datetime.now()
        logger.info("=" * 80)
        logger.info("RAG News Generation Pipeline Started")
        logger.info(f"Start time: {self.start_time}")
        logger.info("=" * 80)
        
        # Initialize
        self.initialize()
        
        # Process each bill
        for bill_info in TARGET_BILLS:
            bill_id = bill_info["bill_id"]
            logger.info(f"\n{'=' * 80}")
            logger.info(f"Processing Bill: {bill_id}")
            logger.info(f"{'=' * 80}")
            
            try:
                # Fetch bill data
                bill_data = self.fetch_and_cache_bill_data(bill_info)
                
                # Create question tasks
                self.create_question_tasks(bill_info, bill_data)
                
                # Wait for questions to complete
                if not self.wait_for_questions_completion(bill_id, timeout=300):
                    logger.error(f"Failed to complete all questions for {bill_id}")
                    continue
                
                # Collect answers
                question_answers = self.collect_question_answers(bill_id)
                
                # Generate article
                self.generate_article_for_bill(bill_info, bill_data, question_answers)
                
            except Exception as e:
                logger.error(f"Error processing {bill_id}: {e}")
                self.state_store.log_error(bill_id, "Processing failed", str(e))
        
        # Wait for all articles to complete
        logger.info("\n" + "=" * 80)
        logger.info("Waiting for article generation to complete...")
        logger.info("=" * 80)
        
        if not self.wait_for_article_completion(timeout=600):
            logger.warning("Not all articles completed within timeout")
        
        # Export results
        self.export_articles_to_json()
        
        # Calculate timing
        self.end_time = datetime.now()
        duration = (self.end_time - self.start_time).total_seconds()
        
        logger.info("\n" + "=" * 80)
        logger.info("Pipeline Completed")
        logger.info(f"Start time: {self.start_time}")
        logger.info(f"End time: {self.end_time}")
        logger.info(f"Duration: {duration:.2f} seconds ({duration/60:.2f} minutes)")
        logger.info(f"Articles generated: {len(self.state_store.get_all_articles())}/{len(TARGET_BILLS)}")
        logger.info("=" * 80)
        
        # Write benchmark log
        with open("logs/benchmark.log", 'w') as f:
            f.write(f"RAG News Generation Pipeline Benchmark\n")
            f.write(f"{'=' * 80}\n")
            f.write(f"Start time: {self.start_time}\n")
            f.write(f"End time: {self.end_time}\n")
            f.write(f"Duration: {duration:.2f} seconds ({duration/60:.2f} minutes)\n")
            f.write(f"Bills processed: {len(TARGET_BILLS)}\n")
            f.write(f"Articles generated: {len(self.state_store.get_all_articles())}\n")
            f.write(f"Average time per article: {duration/len(TARGET_BILLS):.2f} seconds\n")
        
        self.producer.close()


if __name__ == "__main__":
    controller = Controller()
    controller.run()

