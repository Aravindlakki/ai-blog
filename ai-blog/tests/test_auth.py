import unittest
from unittest.mock import MagicMock
from sqlalchemy.orm import Session
from src.auth import hash_password, verify_password, register_user, authenticate_user
from src.db import User

class TestAuth(unittest.TestCase):
    """Test Suite for Authentication and Security."""

    def test_password_hashing(self):
        """Tests that password hashing and verification work correctly."""
        password = "SuperSecretPassword123"
        hashed = hash_password(password)
        
        # Hashed should be different from original
        self.assertNotEqual(password, hashed)
        
        # Verification should pass
        self.assertTrue(verify_password(password, hashed))
        
        # Verification with wrong password should fail
        self.assertFalse(verify_password("wrong_password", hashed))

    def test_register_user_validation(self):
        """Tests registration input validation."""
        mock_db = MagicMock(spec=Session)
        
        # Test missing username
        with self.assertRaises(ValueError):
            register_user(mock_db, "", "test@email.com", "password")
            
        # Test missing email
        with self.assertRaises(ValueError):
            register_user(mock_db, "user", "", "password")

        # Test missing password
        with self.assertRaises(ValueError):
            register_user(mock_db, "user", "test@email.com", "")
            
    def test_authenticate_user_not_found(self):
        """Tests authentication when user does not exist in db."""
        mock_db = MagicMock(spec=Session)
        mock_db.query().filter().first.return_value = None
        
        user = authenticate_user(mock_db, "nonexistent", "password")
        self.assertIsNone(user)
