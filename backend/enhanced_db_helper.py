import mysql.connector
from mysql.connector import pooling
import os
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
import hashlib
import secrets

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self):
        self.pool_name = "exam_proctoring_pool"
        self.pool_size = 5
        self.pool = None
        self._init_connection_pool()
    
    def _init_connection_pool(self):
        """Initialize connection pool"""
        try:
            config = {
                'host': os.getenv('DB_HOST', 'localhost'),
                'user': os.getenv('DB_USER', 'root'),
                'password': os.getenv('DB_PASSWORD', 'root'),
                'database': os.getenv('DB_NAME', 'quizo'),
                'pool_name': self.pool_name,
                'pool_size': self.pool_size,
                'pool_reset_session': True,
                'autocommit': True
            }
            
            self.pool = pooling.MySQLConnectionPool(**config)
            logger.info("Database connection pool initialized successfully")
            
        except mysql.connector.Error as err:
            logger.error(f"Error creating connection pool: {err}")
            raise
    
    def get_connection(self):
        """Get connection from pool"""
        try:
            return self.pool.get_connection()
        except mysql.connector.Error as err:
            logger.error(f"Error getting connection from pool: {err}")
            raise
    
    def _hash_password(self, password: str) -> str:
        """Hash password with salt"""
        salt = secrets.token_hex(32)
        pwdhash = hashlib.pbkdf2_hmac('sha256', 
                                    password.encode('utf-8'), 
                                    salt.encode('utf-8'), 
                                    100000)
        return salt + pwdhash.hex()
    
    def _verify_password(self, stored_password: str, provided_password: str) -> bool:
        """Verify password against hash"""
        salt = stored_password[:64]
        stored_hash = stored_password[64:]
        pwdhash = hashlib.pbkdf2_hmac('sha256', 
                                    provided_password.encode('utf-8'), 
                                    salt.encode('utf-8'), 
                                    100000)
        return pwdhash.hex() == stored_hash

    def create_tables(self):
        """Create database tables if they don't exist"""
        connection = None
        cursor = None
        
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            # Users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    username VARCHAR(100) NOT NULL,
                    password_hash VARCHAR(200) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP NULL,
                    is_active BOOLEAN DEFAULT TRUE,
                    role ENUM('student', 'admin') DEFAULT 'student'
                )
            """)
            
            # Quiz sessions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS quiz_sessions (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT,
                    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP NULL,
                    score INT DEFAULT 0,
                    total_questions INT DEFAULT 0,
                    time_taken INT DEFAULT 0,
                    violations JSON,
                    status ENUM('in_progress', 'completed', 'terminated') DEFAULT 'in_progress',
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                )
            """)
            
            # Quiz answers table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS quiz_answers (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    session_id INT,
                    question_number INT,
                    selected_answer TEXT,
                    is_correct BOOLEAN,
                    time_spent INT DEFAULT 0,
                    answered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES quiz_sessions(id) ON DELETE CASCADE
                )
            """)
            
            # Proctoring events table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS proctoring_events (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    session_id INT,
                    event_type ENUM('face_not_detected', 'multiple_faces', 'suspicious_object', 
                                   'eye_tracking_violation', 'mouth_movement', 'head_pose_violation') NOT NULL,
                    confidence FLOAT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    details JSON,
                    FOREIGN KEY (session_id) REFERENCES quiz_sessions(id) ON DELETE CASCADE
                )
            """)
            
            connection.commit()
            logger.info("Database tables created successfully")
            
        except mysql.connector.Error as err:
            logger.error(f"Error creating tables: {err}")
            if connection:
                connection.rollback()
            raise
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def create_user(self, email: str, username: str, password: str) -> bool:
        """Create new user with hashed password"""
        connection = None
        cursor = None
        
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            password_hash = self._hash_password(password)
            
            query = """
                INSERT INTO users (email, username, password_hash) 
                VALUES (%s, %s, %s)
            """
            cursor.execute(query, (email, username, password_hash))
            connection.commit()
            
            logger.info(f"User created successfully: {email}")
            return True
            
        except mysql.connector.IntegrityError:
            logger.warning(f"User already exists: {email}")
            return False
        except mysql.connector.Error as err:
            logger.error(f"Error creating user: {err}")
            if connection:
                connection.rollback()
            return False
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def authenticate_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate user and return user info"""
        connection = None
        cursor = None
        
        try:
            connection = self.get_connection()
            cursor = connection.cursor(dictionary=True)
            
            query = """
                SELECT id, email, username, password_hash, role, is_active
                FROM users 
                WHERE email = %s AND is_active = TRUE
            """
            cursor.execute(query, (email,))
            user = cursor.fetchone()
            
            if user and self._verify_password(user['password_hash'], password):
                # Update last login
                update_query = "UPDATE users SET last_login = NOW() WHERE id = %s"
                cursor.execute(update_query, (user['id'],))
                connection.commit()
                
                # Remove password hash from returned data
                del user['password_hash']
                return user
            
            return None
            
        except mysql.connector.Error as err:
            logger.error(f"Error authenticating user: {err}")
            return None
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def create_quiz_session(self, user_id: int, total_questions: int) -> Optional[int]:
        """Create new quiz session"""
        connection = None
        cursor = None
        
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            query = """
                INSERT INTO quiz_sessions (user_id, total_questions) 
                VALUES (%s, %s)
            """
            cursor.execute(query, (user_id, total_questions))
            session_id = cursor.lastrowid
            connection.commit()
            
            return session_id
            
        except mysql.connector.Error as err:
            logger.error(f"Error creating quiz session: {err}")
            return None
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def record_answer(self, session_id: int, question_number: int, 
                     selected_answer: str, is_correct: bool, time_spent: int) -> bool:
        """Record quiz answer"""
        connection = None
        cursor = None
        
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            query = """
                INSERT INTO quiz_answers 
                (session_id, question_number, selected_answer, is_correct, time_spent) 
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(query, (session_id, question_number, selected_answer, is_correct, time_spent))
            connection.commit()
            
            return True
            
        except mysql.connector.Error as err:
            logger.error(f"Error recording answer: {err}")
            return False
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def complete_quiz_session(self, session_id: int, score: int, time_taken: int) -> bool:
        """Mark quiz session as completed"""
        connection = None
        cursor = None
        
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            query = """
                UPDATE quiz_sessions 
                SET completed_at = NOW(), score = %s, time_taken = %s, status = 'completed'
                WHERE id = %s
            """
            cursor.execute(query, (score, time_taken, session_id))
            connection.commit()
            
            return True
            
        except mysql.connector.Error as err:
            logger.error(f"Error completing quiz session: {err}")
            return False
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def record_proctoring_event(self, session_id: int, event_type: str, 
                               confidence: float, details: Dict) -> bool:
        """Record proctoring violation"""
        connection = None
        cursor = None
        
        try:
            connection = self.get_connection()
            cursor = connection.cursor()
            
            query = """
                INSERT INTO proctoring_events 
                (session_id, event_type, confidence, details) 
                VALUES (%s, %s, %s, %s)
            """
            cursor.execute(query, (session_id, event_type, confidence, str(details)))
            connection.commit()
            
            return True
            
        except mysql.connector.Error as err:
            logger.error(f"Error recording proctoring event: {err}")
            return False
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

    def get_user_quiz_history(self, user_id: int) -> List[Dict]:
        """Get user's quiz history"""
        connection = None
        cursor = None
        
        try:
            connection = self.get_connection()
            cursor = connection.cursor(dictionary=True)
            
            query = """
                SELECT s.*, COUNT(v.id) as violation_count
                FROM quiz_sessions s
                LEFT JOIN proctoring_events v ON s.id = v.session_id
                WHERE s.user_id = %s
                GROUP BY s.id
                ORDER BY s.started_at DESC
            """
            cursor.execute(query, (user_id,))
            return cursor.fetchall()
            
        except mysql.connector.Error as err:
            logger.error(f"Error getting quiz history: {err}")
            return []
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()

# Global database manager instance
db_manager = DatabaseManager()

# Legacy functions for backward compatibility
def insert_signup(email: str, username: str, password: str) -> int:
    """Legacy function for backward compatibility"""
    return 1 if db_manager.create_user(email, username, password) else -1

def search_login_credentials(email: str, password: str) -> bool:
    """Legacy function for backward compatibility"""
    return db_manager.authenticate_user(email, password) is not None
