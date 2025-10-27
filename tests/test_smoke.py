"""
Smoke tests for RAG News Generation System
"""
import pytest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.config import TARGET_BILLS, REQUIRED_QUESTIONS, KAFKA_TOPICS
from src.utils.state_store import StateStore
from src.utils.congress_api import CongressAPIClient
from src.utils.kafka_utils import TaskMessage


class TestConfiguration:
    """Test configuration settings"""
    
    def test_target_bills_count(self):
        """Test that we have 10 target bills"""
        assert len(TARGET_BILLS) == 10, "Should have 10 target bills"
    
    def test_required_questions_count(self):
        """Test that we have 7 required questions"""
        assert len(REQUIRED_QUESTIONS) == 7, "Should have 7 required questions"
    
    def test_kafka_topics_defined(self):
        """Test that all Kafka topics are defined"""
        required_topics = [
            "query_input", "query_output",
            "hyperlink_input", "hyperlink_output",
            "draft_input", "draft_output",
            "error"
        ]
        for topic in required_topics:
            assert topic in KAFKA_TOPICS, f"Topic {topic} should be defined"


class TestStateStore:
    """Test state store functionality"""
    
    def test_state_store_initialization(self):
        """Test that state store can be initialized"""
        store = StateStore(db_path=":memory:")
        assert store is not None
    
    def test_create_and_update_task(self):
        """Test creating and updating tasks"""
        store = StateStore(db_path=":memory:")
        
        # Create task
        created = store.create_task("test-bill-1", 0, "question")
        assert created, "Task should be created"
        
        # Update task
        updated = store.update_task_status("test-bill-1", 0, "question", "completed", result="Test result")
        assert updated, "Task should be updated"
        
        # Get status
        status = store.get_task_status("test-bill-1", 0, "question")
        assert status == "completed", "Status should be completed"
    
    def test_save_and_retrieve_article(self):
        """Test saving and retrieving articles"""
        store = StateStore(db_path=":memory:")
        
        # Save article
        saved = store.save_article(
            bill_id="test-bill-1",
            bill_title="Test Bill",
            sponsor_bioguide_id="T000001",
            bill_committee_ids=["HSIF00", "SSEG00"],
            article_content="# Test Article\n\nThis is a test."
        )
        assert saved, "Article should be saved"
        
        # Retrieve articles
        articles = store.get_all_articles()
        assert len(articles) == 1, "Should have 1 article"
        assert articles[0]["bill_id"] == "test-bill-1"


class TestCongressAPI:
    """Test Congress API client"""
    
    def test_client_initialization(self):
        """Test that API client can be initialized"""
        client = CongressAPIClient()
        assert client is not None
    
    def test_api_request_structure(self):
        """Test API request method exists"""
        client = CongressAPIClient()
        assert hasattr(client, '_make_request')
        assert hasattr(client, 'get_bill')
        assert hasattr(client, 'get_bill_actions')


class TestKafkaMessages:
    """Test Kafka message schemas"""
    
    def test_task_message_creation(self):
        """Test creating a task message"""
        message = TaskMessage(
            bill_id="test-bill-1",
            question_id=0,
            task_type="question",
            payload={"test": "data"}
        )
        assert message.bill_id == "test-bill-1"
        assert message.question_id == 0
    
    def test_task_message_serialization(self):
        """Test serializing task message to JSON"""
        message = TaskMessage(
            bill_id="test-bill-1",
            question_id=0,
            task_type="question",
            payload={"test": "data"}
        )
        json_str = message.to_json()
        assert isinstance(json_str, str)
        assert "test-bill-1" in json_str
    
    def test_task_message_deserialization(self):
        """Test deserializing task message from JSON"""
        message = TaskMessage(
            bill_id="test-bill-1",
            question_id=0,
            task_type="question",
            payload={"test": "data"}
        )
        json_str = message.to_json()
        restored = TaskMessage.from_json(json_str)
        assert restored.bill_id == message.bill_id
        assert restored.question_id == message.question_id


class TestBillStructure:
    """Test bill data structure"""
    
    def test_bill_info_structure(self):
        """Test that bill info has required fields"""
        bill = TARGET_BILLS[0]
        assert "bill_id" in bill
        assert "bill_type" in bill
        assert "bill_number" in bill
        assert "congress" in bill


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

