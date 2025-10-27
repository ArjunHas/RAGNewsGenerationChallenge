"""
Configuration module for RAG News Generation System
"""
import os
from typing import List

# Congress.gov API Configuration
CONGRESS_API_KEY = os.getenv("CONGRESS_API_KEY", "")
CONGRESS_API_BASE_URL = "https://api.congress.gov/v3"

# Kafka Configuration
KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
KAFKA_TOPICS = {
    "query_input": "query.input",
    "query_output": "query.output",
    "hyperlink_input": "hyperlink.input",
    "hyperlink_output": "hyperlink.output",
    "draft_input": "draft.input",
    "draft_output": "draft.output",
    "error": "error.output"
}

# Database Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./task_tracking.db")

# LLM Configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b")

# System Configuration
MAX_WORKERS = int(os.getenv("MAX_WORKERS", "5"))
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))

# Target Bills for Processing
TARGET_BILLS: List[dict] = [
    {"bill_id": "hr1-118", "bill_type": "hr", "bill_number": "1", "congress": "118"},
    {"bill_id": "hr5371-118", "bill_type": "hr", "bill_number": "5371", "congress": "118"},
    {"bill_id": "hr5401-118", "bill_type": "hr", "bill_number": "5401", "congress": "118"},
    {"bill_id": "s2296-118", "bill_type": "s", "bill_number": "2296", "congress": "118"},
    {"bill_id": "s24-118", "bill_type": "s", "bill_number": "24", "congress": "118"},
    {"bill_id": "s2882-118", "bill_type": "s", "bill_number": "2882", "congress": "118"},
    {"bill_id": "s499-118", "bill_type": "s", "bill_number": "499", "congress": "118"},
    {"bill_id": "sres412-118", "bill_type": "sres", "bill_number": "412", "congress": "118"},
    {"bill_id": "hres353-118", "bill_type": "hres", "bill_number": "353", "congress": "118"},
    {"bill_id": "hr1968-118", "bill_type": "hr", "bill_number": "1968", "congress": "118"},
]

# Required Questions
REQUIRED_QUESTIONS = [
    "What does this bill do? Where is it in the process?",
    "What committees is this bill in?",
    "Who is the sponsor?",
    "Who cosponsored this bill? Are any of the cosponsors on the committee that the bill is in?",
    "Have any hearings happened on the bill? If so, what were the findings?",
    "Have any amendments been proposed on the bill? If so, who proposed them and what do they do?",
    "Have any votes happened on the bill? If so, was it a party-line vote or a bipartisan one?"
]

