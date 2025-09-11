#!/usr/bin/env python3
"""
Simple Database Helper - No MySQL Required
In-memory storage for basic functionality
"""

import json
import hashlib
import os
from datetime import datetime
from typing import Optional, Dict, List, Any

class SimpleDatabase:
    def __init__(self, data_file: str = "users_data.json"):
        self.data_file = data_file
        self.data = {
            'users': [],
            'quiz_sessions': []
        }
        self.load_data()
    
    def load_data(self):
        """Load data from JSON file"""
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r') as f:
                    self.data = json.load(f)
                print(f"Loaded user data from {self.data_file}")
        except Exception as e:
            print(f"Could not load data file: {e}")
            # Start with empty data
            self.data = {'users': [], 'quiz_sessions': []}
    
    def save_data(self):
        """Save data to JSON file"""
        try:
            with open(self.data_file, 'w') as f:
                json.dump(self.data, f, indent=2, default=str)
        except Exception as e:
            print(f"Could not save data: {e}")
    
    def hash_password(self, password: str) -> str:
        """Simple password hashing"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def find_user_by_email(self, email: str) -> Optional[Dict]:
        """Find user by email"""
        for user in self.data['users']:
            if user['email'] == email:
                return user
        return None
    
    def create_user(self, email: str, username: str, password: str) -> bool:
        """Create new user"""
        # Check if user already exists
        if self.find_user_by_email(email):
            return False
        
        user = {
            'id': len(self.data['users']) + 1,
            'email': email,
            'username': username,
            'password_hash': self.hash_password(password),
            'created_at': datetime.now().isoformat(),
            'is_active': True
        }
        
        self.data['users'].append(user)
        self.save_data()
        print(f"User created: {email}")
        return True
    
    def authenticate_user(self, email: str, password: str):
        """Authenticate user and return user info if successful"""
        user = self.find_user_by_email(email)
        if user and user['password_hash'] == self.hash_password(password):
            # Return user info without password hash
            return {
                'id': user['id'],
                'email': user['email'],
                'username': user['username'],
                'role': 'student',
                'is_active': user['is_active']
            }
        return None

# Global database instance
simple_db = SimpleDatabase()

def insert_signup(email: str, username: str, password: str) -> int:
    """Insert new user signup - compatible with existing code"""
    try:
        if simple_db.create_user(email, username, password):
            return 1
        else:
            return -1
    except Exception as e:
        print(f"Error in insert_signup: {e}")
        return -1

def search_login_credentials(email: str, password: str) -> bool:
    """Search login credentials - compatible with existing code"""
    try:
        user = simple_db.authenticate_user(email, password)
        return user is not None
    except Exception as e:
        print(f"Error in search_login_credentials: {e}")
        return False

# Mock database manager for compatibility
class MockDBManager:
    def create_tables(self):
        """Mock table creation"""
        print("Using simple database - no tables to create")
        return True
    
    def get_user_quiz_history(self, user_id):
        """Mock quiz history"""
        return []

db_manager = MockDBManager()

if __name__ == "__main__":
    # Test the simple database
    print("Testing simple database...")
    
    # Test user creation
    result = insert_signup("test@example.com", "testuser", "password123")
    print(f"User creation result: {result}")
    
    # Test authentication
    auth_result = search_login_credentials("test@example.com", "password123")
    print(f"Authentication result: {auth_result}")
    
    # Test wrong password
    wrong_auth = search_login_credentials("test@example.com", "wrongpassword")
    print(f"Wrong password result: {wrong_auth}")
