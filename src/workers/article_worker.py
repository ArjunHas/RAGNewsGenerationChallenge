"""
Article Generator Worker - Assembles answers into cohesive Markdown articles
"""
import time
import json
import re
from typing import Dict
from src.config import KAFKA_TOPICS, REQUIRED_QUESTIONS
from src.utils.kafka_utils import KafkaConsumerClient, KafkaProducerClient, TaskMessage
from src.utils.state_store import StateStore
from src.llm.ollama_client import OllamaClient
from src.utils.logger import setup_logger

logger = setup_logger(__name__, "logs/article_worker.log")


class ArticleWorker:
    """Worker that generates complete articles"""
    
    def __init__(self):
        self.llm_client = OllamaClient()
        self.state_store = StateStore()
        self.producer = KafkaProducerClient()
        self.consumer = KafkaConsumerClient(
            topics=[KAFKA_TOPICS["draft_input"]],
            group_id="article-workers"
        )
        self.running = True
    
    def generate_congress_links(self, bill_data: Dict, text: str) -> str:
        """
        Add hyperlinks to Congress.gov for entities mentioned in text
        
        Args:
            bill_data: Bill data containing entities
            text: Article text
            
        Returns:
            Text with added hyperlinks
        """
        entities = {}
        
        # Extract bill info
        bill = bill_data.get("bill", {})
        congress = bill.get("congress", "118")
        bill_type = bill.get("type", "").lower()
        bill_number = bill.get("number", "")
        
        # Add bill link
        if bill_number:
            bill_url = f"https://www.congress.gov/bill/{congress}th-congress/{bill_type}-bill/{bill_number}"
            entities[f"{bill_type.upper()}.{bill_number}"] = bill_url
            entities[f"{bill_type.upper()}. {bill_number}"] = bill_url
        
        # Add sponsor link
        sponsor = bill.get("sponsors", [{}])[0] if bill.get("sponsors") else {}
        if sponsor:
            sponsor_name = sponsor.get("fullName", "")
            bioguide_id = sponsor.get("bioguideId", "")
            if sponsor_name and bioguide_id:
                sponsor_url = f"https://www.congress.gov/member/{bioguide_id.lower()}"
                entities[sponsor_name] = sponsor_url
        
        # Add committee links
        committees = bill_data.get("committees", [])
        for committee in committees:
            committee_name = committee.get("name", "")
            system_code = committee.get("systemCode", "")
            if committee_name and system_code:
                committee_url = f"https://www.congress.gov/committee/{system_code}"
                entities[committee_name] = committee_url
        
        # Add cosponsor links
        cosponsors = bill_data.get("cosponsors", [])
        for cosponsor in cosponsors[:20]:  # Limit to avoid too many
            cosponsor_name = cosponsor.get("fullName", "")
            bioguide_id = cosponsor.get("bioguideId", "")
            if cosponsor_name and bioguide_id:
                cosponsor_url = f"https://www.congress.gov/member/{bioguide_id.lower()}"
                entities[cosponsor_name] = cosponsor_url
        
        # Apply links
        result = self.llm_client.add_hyperlinks(text, entities)
        return result
    
    def format_article(self, bill_data: Dict, question_answers: Dict[int, str]) -> str:
        """
        Format the article with proper structure
        
        Args:
            bill_data: Bill data
            question_answers: Map of question ID to answer
            
        Returns:
            Formatted Markdown article
        """
        bill = bill_data.get("bill", {})
        bill_title = bill.get("title", "Unknown Bill")
        bill_type = bill.get("type", "").upper()
        bill_number = bill.get("number", "")
        congress = bill.get("congress", "118")
        
        # Generate article header
        article = f"## {bill_title} ({bill_type}.{bill_number})\n\n"
        
        # Add bill link
        bill_url = f"https://www.congress.gov/bill/{congress}th-congress/{bill_type.lower()}-bill/{bill_number}"
        article += f"[View Full Bill Text]({bill_url})\n\n"
        
        # Generate article body using LLM
        article_body = self.llm_client.generate_article(bill_data, question_answers)
        
        if article_body:
            article += article_body
        else:
            # Fallback: use question-answer format
            logger.warning("LLM article generation failed, using Q&A format")
            for q_id, answer in sorted(question_answers.items()):
                question = REQUIRED_QUESTIONS[q_id]
                article += f"\n### {question}\n\n{answer}\n"
        
        # Add hyperlinks
        article = self.generate_congress_links(bill_data, article)
        
        return article
    
    def process_task(self, task: TaskMessage):
        """Process an article generation task"""
        bill_id = task.bill_id
        bill_data = task.payload.get("bill_data", {})
        question_answers = task.payload.get("question_answers", {})
        
        logger.info(f"Generating article for bill {bill_id}")
        
        try:
            # Check if we have all answers
            if len(question_answers) < len(REQUIRED_QUESTIONS):
                logger.warning(f"Not all questions answered for {bill_id}: {len(question_answers)}/{len(REQUIRED_QUESTIONS)}")
            
            # Generate article
            article_content = self.format_article(bill_data, question_answers)
            
            # Extract metadata
            bill = bill_data.get("bill", {})
            bill_title = bill.get("title", "Unknown Bill")
            sponsor = bill.get("sponsors", [{}])[0] if bill.get("sponsors") else {}
            sponsor_bioguide_id = sponsor.get("bioguideId", "")
            
            committees = bill_data.get("committees", [])
            committee_ids = [c.get("systemCode", "") for c in committees if c.get("systemCode")]
            
            # Save to state store
            self.state_store.save_article(
                bill_id=bill_id,
                bill_title=bill_title,
                sponsor_bioguide_id=sponsor_bioguide_id,
                bill_committee_ids=committee_ids,
                article_content=article_content
            )
            
            # Send to output topic
            output_task = TaskMessage(
                bill_id=bill_id,
                question_id=-1,
                task_type="article_completed",
                payload={
                    "bill_id": bill_id,
                    "bill_title": bill_title,
                    "sponsor_bioguide_id": sponsor_bioguide_id,
                    "bill_committee_ids": committee_ids,
                    "article_content": article_content
                }
            )
            self.producer.send_task(KAFKA_TOPICS["draft_output"], output_task)
            
            logger.info(f"Article generated for {bill_id}")
        
        except Exception as e:
            logger.error(f"Error generating article: {e}")
            self.state_store.log_error(bill_id, "Article generation failed", str(e))
    
    def run(self):
        """Main worker loop"""
        logger.info("Article Worker started")
        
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
        logger.info("Article Worker stopped")


if __name__ == "__main__":
    worker = ArticleWorker()
    worker.run()

