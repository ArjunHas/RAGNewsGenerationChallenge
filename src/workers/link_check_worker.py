"""
Link Check Worker - Validates hyperlinks in generated content
"""
import time
import re
import requests
from typing import List, Tuple
from src.config import KAFKA_TOPICS
from src.utils.kafka_utils import KafkaConsumerClient, KafkaProducerClient, TaskMessage
from src.utils.state_store import StateStore
from src.utils.logger import setup_logger

logger = setup_logger(__name__, "logs/link_check_worker.log")


class LinkCheckWorker:
    """Worker that validates hyperlinks"""
    
    def __init__(self):
        self.state_store = StateStore()
        self.producer = KafkaProducerClient()
        self.consumer = KafkaConsumerClient(
            topics=[KAFKA_TOPICS["hyperlink_input"]],
            group_id="link-check-workers"
        )
        self.running = True
        self.session = requests.Session()
    
    def extract_links(self, text: str) -> List[Tuple[str, str]]:
        """
        Extract Markdown links from text
        
        Returns:
            List of (link_text, url) tuples
        """
        # Regex pattern for Markdown links: [text](url)
        pattern = r'\[([^\]]+)\]\(([^\)]+)\)'
        matches = re.findall(pattern, text)
        return matches
    
    def check_link(self, url: str) -> bool:
        """
        Check if a URL is valid and returns HTTP 200
        
        Args:
            url: URL to check
            
        Returns:
            True if valid and returns 200
        """
        try:
            response = self.session.head(url, timeout=10, allow_redirects=True)
            if response.status_code == 200:
                return True
            
            # Try GET if HEAD fails
            response = self.session.get(url, timeout=10, allow_redirects=True)
            return response.status_code == 200
        except Exception as e:
            logger.warning(f"Link check failed for {url}: {e}")
            return False
    
    def validate_links(self, text: str) -> Tuple[bool, List[str]]:
        """
        Validate all links in text
        
        Returns:
            Tuple of (all_valid, list_of_invalid_urls)
        """
        links = self.extract_links(text)
        invalid_urls = []
        
        for link_text, url in links:
            logger.info(f"Checking link: {link_text} -> {url}")
            if not self.check_link(url):
                invalid_urls.append(url)
                logger.warning(f"Invalid link: {url}")
        
        all_valid = len(invalid_urls) == 0
        return all_valid, invalid_urls
    
    def process_task(self, task: TaskMessage):
        """Process a link checking task"""
        bill_id = task.bill_id
        text = task.payload.get("text", "")
        
        logger.info(f"Processing link check for bill {bill_id}")
        
        try:
            # Validate all links
            all_valid, invalid_urls = self.validate_links(text)
            
            if all_valid:
                logger.info(f"All links valid for {bill_id}")
                status = "completed"
            else:
                logger.warning(f"Found {len(invalid_urls)} invalid links for {bill_id}")
                status = "completed_with_warnings"
            
            # Send result to output topic
            output_task = TaskMessage(
                bill_id=bill_id,
                question_id=-1,  # Not question-specific
                task_type="link_check_completed",
                payload={
                    "text": text,
                    "all_valid": all_valid,
                    "invalid_urls": invalid_urls
                }
            )
            self.producer.send_task(KAFKA_TOPICS["hyperlink_output"], output_task)
            
            logger.info(f"Link check completed for {bill_id}")
        
        except Exception as e:
            logger.error(f"Error processing link check: {e}")
            self.state_store.log_error(bill_id, "Link check failed", str(e))
    
    def run(self):
        """Main worker loop"""
        logger.info("Link Check Worker started")
        
        while self.running:
            try:
                task = self.consumer.consume_task()
                if task:
                    self.process_task(task)
                else:
                    time.sleep(1)
            except KeyboardInterrupt:
                logger.info("Shutting down...")
                self.running = False
            except Exception as e:
                logger.error(f"Worker error: {e}")
                time.sleep(5)
        
        self.consumer.close()
        self.producer.close()
        logger.info("Link Check Worker stopped")


if __name__ == "__main__":
    worker = LinkCheckWorker()
    worker.run()

