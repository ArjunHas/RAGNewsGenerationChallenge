"""
Kafka utilities and message schemas
"""
import json
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from kafka import KafkaProducer, KafkaConsumer
from kafka.errors import KafkaError
from src.config import KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPICS
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


@dataclass
class TaskMessage:
    """Schema for Kafka task messages"""
    bill_id: str
    question_id: int
    task_type: str
    payload: Dict[str, Any]
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict())
    
    @classmethod
    def from_json(cls, json_str: str) -> 'TaskMessage':
        """Create from JSON string"""
        data = json.loads(json_str)
        return cls(**data)


class KafkaProducerClient:
    """Wrapper for Kafka Producer"""
    
    def __init__(self, bootstrap_servers: str = None):
        self.bootstrap_servers = bootstrap_servers or KAFKA_BOOTSTRAP_SERVERS
        self.producer = None
        self._connect()
    
    def _connect(self):
        """Initialize Kafka producer"""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=self.bootstrap_servers.split(","),
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                acks='all',
                retries=3
            )
            logger.info(f"Kafka producer connected to {self.bootstrap_servers}")
        except KafkaError as e:
            logger.error(f"Failed to connect Kafka producer: {e}")
            self.producer = None
    
    def send_message(self, topic: str, message: Dict) -> bool:
        """
        Send a message to a Kafka topic
        
        Args:
            topic: Topic name
            message: Message dictionary
            
        Returns:
            True if sent successfully
        """
        if not self.producer:
            logger.error("Kafka producer not connected")
            return False
        
        try:
            future = self.producer.send(topic, message)
            future.get(timeout=10)  # Wait for send to complete
            logger.info(f"Message sent to topic {topic}")
            return True
        except KafkaError as e:
            logger.error(f"Failed to send message to {topic}: {e}")
            return False
    
    def send_task(self, topic: str, task: TaskMessage) -> bool:
        """Send a task message"""
        return self.send_message(topic, task.to_dict())
    
    def close(self):
        """Close the producer"""
        if self.producer:
            self.producer.close()
            logger.info("Kafka producer closed")


class KafkaConsumerClient:
    """Wrapper for Kafka Consumer"""
    
    def __init__(self, topics: list, group_id: str, bootstrap_servers: str = None):
        self.bootstrap_servers = bootstrap_servers or KAFKA_BOOTSTRAP_SERVERS
        self.topics = topics
        self.group_id = group_id
        self.consumer = None
        self._connect()
    
    def _connect(self):
        """Initialize Kafka consumer"""
        try:
            self.consumer = KafkaConsumer(
                *self.topics,
                bootstrap_servers=self.bootstrap_servers.split(","),
                group_id=self.group_id,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                auto_offset_reset='earliest',
                enable_auto_commit=True
            )
            logger.info(f"Kafka consumer connected to {self.bootstrap_servers}, topics: {self.topics}")
        except KafkaError as e:
            logger.error(f"Failed to connect Kafka consumer: {e}")
            self.consumer = None
    
    def poll_messages(self, timeout_ms: int = 1000, max_records: int = 100):
        """
        Poll for messages
        
        Args:
            timeout_ms: Timeout in milliseconds
            max_records: Maximum number of records to return
            
        Yields:
            Message dictionaries
        """
        if not self.consumer:
            logger.error("Kafka consumer not connected")
            return
        
        try:
            messages = self.consumer.poll(timeout_ms=timeout_ms, max_records=max_records)
            for topic_partition, records in messages.items():
                for record in records:
                    yield record.value
        except KafkaError as e:
            logger.error(f"Error polling messages: {e}")
    
    def consume_task(self) -> Optional[TaskMessage]:
        """Consume a single task message"""
        for message in self.poll_messages(timeout_ms=1000, max_records=1):
            try:
                return TaskMessage(**message)
            except Exception as e:
                logger.error(f"Failed to parse task message: {e}")
                return None
        return None
    
    def close(self):
        """Close the consumer"""
        if self.consumer:
            self.consumer.close()
            logger.info("Kafka consumer closed")


def create_topics_if_needed():
    """Create Kafka topics if they don't exist (requires admin client)"""
    from kafka.admin import KafkaAdminClient, NewTopic
    
    try:
        admin_client = KafkaAdminClient(
            bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS.split(",")
        )
        
        topic_list = [
            NewTopic(name=topic, num_partitions=3, replication_factor=1)
            for topic in KAFKA_TOPICS.values()
        ]
        
        admin_client.create_topics(new_topics=topic_list, validate_only=False)
        logger.info("Kafka topics created")
        admin_client.close()
    except Exception as e:
        logger.warning(f"Failed to create topics (they may already exist): {e}")

