import unittest
from unittest.mock import MagicMock, patch
from src.ai import BlogGenerator, BlogGenerationResult, FAQItem, SocialPosts

class TestAIEngine(unittest.TestCase):
    """Test Suite for AI structured generation and schema parsing."""

    @patch('src.ai.genai.Client')
    def test_generate_blog_structured(self, mock_client_class):
        """Tests that BlogGenerator parses structural outputs correctly when mocked."""
        # 1. Arrange mock response
        mock_response = MagicMock()
        mock_response.text = """
        {
            "title": "Mocked Title",
            "content": "# Head\\nContent",
            "meta_description": "Meta description content",
            "seo_score": 95,
            "seo_suggestions": ["Include an image", "Add links"],
            "summary": "This is a summary",
            "faqs": [
                {"question": "Q1", "answer": "A1"}
            ],
            "social_posts": {
                "twitter": "tweet content #cool",
                "linkedin": "linkedin article info"
            }
        }
        """
        
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response
        mock_client_class.return_value = mock_client
        
        # Override Config to skip real check or supply fake key
        from src.config import Config
        Config.GOOGLE_API_KEY = "dummy_key"
        
        # 2. Act
        generator = BlogGenerator()
        result = generator.generate_blog(
            topic="Test Topic",
            category="Technology",
            tone="Professional",
            word_count=500
        )
        
        # 3. Assert
        self.assertEqual(result.title, "Mocked Title")
        self.assertEqual(result.seo_score, 95)
        self.assertEqual(len(result.seo_suggestions), 2)
        self.assertEqual(result.social_posts.twitter, "tweet content #cool")
        self.assertEqual(result.faqs[0].question, "Q1")
