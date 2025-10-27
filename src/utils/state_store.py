"""
State Store for tracking task completion status
"""
import sqlite3
import json
from datetime import datetime
from typing import Dict, List, Optional
from contextlib import contextmanager
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class StateStore:
    """SQLite-based state store for tracking task completion"""
    
    def __init__(self, db_path: str = "task_tracking.db"):
        self.db_path = db_path
        self._init_database()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()
    
    def _init_database(self):
        """Initialize database tables"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Tasks table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    bill_id TEXT NOT NULL,
                    question_id INTEGER NOT NULL,
                    task_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    result TEXT,
                    error TEXT,
                    UNIQUE(bill_id, question_id, task_type)
                )
            """)
            
            # Articles table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    bill_id TEXT NOT NULL UNIQUE,
                    bill_title TEXT,
                    sponsor_bioguide_id TEXT,
                    bill_committee_ids TEXT,
                    article_content TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            
            # Errors table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS errors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    bill_id TEXT NOT NULL,
                    error_message TEXT NOT NULL,
                    error_details TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            
            logger.info("Database initialized successfully")
    
    def create_task(self, bill_id: str, question_id: int, task_type: str) -> bool:
        """Create a new task"""
        now = datetime.utcnow().isoformat()
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR IGNORE INTO tasks 
                    (bill_id, question_id, task_type, status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (bill_id, question_id, task_type, "pending", now, now))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to create task: {e}")
            return False
    
    def update_task_status(self, bill_id: str, question_id: int, task_type: str, 
                          status: str, result: str = None, error: str = None) -> bool:
        """Update task status"""
        now = datetime.utcnow().isoformat()
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE tasks 
                    SET status = ?, result = ?, error = ?, updated_at = ?
                    WHERE bill_id = ? AND question_id = ? AND task_type = ?
                """, (status, result, error, now, bill_id, question_id, task_type))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to update task status: {e}")
            return False
    
    def get_task_status(self, bill_id: str, question_id: int, task_type: str) -> Optional[str]:
        """Get task status"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT status FROM tasks 
                    WHERE bill_id = ? AND question_id = ? AND task_type = ?
                """, (bill_id, question_id, task_type))
                row = cursor.fetchone()
                return row[0] if row else None
        except Exception as e:
            logger.error(f"Failed to get task status: {e}")
            return None
    
    def get_task_result(self, bill_id: str, question_id: int, task_type: str) -> Optional[str]:
        """Get task result"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT result FROM tasks 
                    WHERE bill_id = ? AND question_id = ? AND task_type = ?
                """, (bill_id, question_id, task_type))
                row = cursor.fetchone()
                return row[0] if row else None
        except Exception as e:
            logger.error(f"Failed to get task result: {e}")
            return None
    
    def get_completed_questions(self, bill_id: str) -> List[int]:
        """Get list of completed question IDs for a bill"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT DISTINCT question_id FROM tasks 
                    WHERE bill_id = ? AND status = 'completed'
                """, (bill_id,))
                return [row[0] for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to get completed questions: {e}")
            return []
    
    def save_article(self, bill_id: str, bill_title: str, sponsor_bioguide_id: str,
                    bill_committee_ids: List[str], article_content: str) -> bool:
        """Save generated article"""
        now = datetime.utcnow().isoformat()
        committee_ids_json = json.dumps(bill_committee_ids)
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR REPLACE INTO articles 
                    (bill_id, bill_title, sponsor_bioguide_id, bill_committee_ids, 
                     article_content, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (bill_id, bill_title, sponsor_bioguide_id, committee_ids_json,
                      article_content, now, now))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to save article: {e}")
            return False
    
    def get_all_articles(self) -> List[Dict]:
        """Get all saved articles"""
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT bill_id, bill_title, sponsor_bioguide_id, 
                           bill_committee_ids, article_content
                    FROM articles
                    ORDER BY bill_id
                """)
                
                articles = []
                for row in cursor.fetchall():
                    articles.append({
                        "bill_id": row[0],
                        "bill_title": row[1],
                        "sponsor_bioguide_id": row[2],
                        "bill_committee_ids": json.loads(row[3]) if row[3] else [],
                        "article_content": row[4]
                    })
                return articles
        except Exception as e:
            logger.error(f"Failed to get articles: {e}")
            return []
    
    def log_error(self, bill_id: str, error_message: str, error_details: str = None) -> bool:
        """Log an error"""
        now = datetime.utcnow().isoformat()
        
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO errors (bill_id, error_message, error_details, created_at)
                    VALUES (?, ?, ?, ?)
                """, (bill_id, error_message, error_details, now))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Failed to log error: {e}")
            return False
    
    def reset_state(self):
        """Reset all state (for testing)"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM tasks")
            cursor.execute("DELETE FROM articles")
            cursor.execute("DELETE FROM errors")
        logger.info("State reset successfully")

