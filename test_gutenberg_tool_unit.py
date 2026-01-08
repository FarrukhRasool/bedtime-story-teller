"""
Unit tests for Gutenberg Tool
Tests all API methods and functionality
"""

import unittest
import asyncio
import sys
import os
import importlib.util
from unittest.mock import AsyncMock, patch, MagicMock

# Import the module directly to avoid dependency issues
spec = importlib.util.spec_from_file_location(
    "gutenberg_tool", 
    os.path.join(os.path.dirname(__file__), "services", "gutenberg_tool.py")
)
gutenberg_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gutenberg_tool)

GutenbergTool = gutenberg_tool.GutenbergTool


class TestGutenbergTool(unittest.TestCase):
    """Unit tests for GutenbergTool"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.tool = GutenbergTool(timeout=10)
    
    def tearDown(self):
        """Clean up after tests"""
        # Close the client if it exists
        if hasattr(self.tool, 'client'):
            try:
                asyncio.run(self.tool.close())
            except:
                pass
    
    @patch('httpx.AsyncClient')
    async def test_search_success(self, mock_client_class):
        """Test successful book search"""
        # Mock response
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "results": [
                {
                    "id": 11,
                    "title": "Alice's Adventures in Wonderland",
                    "authors": [{"name": "Carroll, Lewis"}],
                    "subjects": ["Fantasy fiction"],
                    "bookshelves": ["Children's Literature"],
                    "download_count": 1000,
                    "formats": {
                        "text/plain; charset=utf-8": "https://www.gutenberg.org/files/11/11-0.txt"
                    }
                }
            ]
        }
        mock_response.raise_for_status = MagicMock()
        
        # Mock client
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        mock_client_class.return_value.__aenter__.return_value = mock_client
        
        # Test search
        results = await self.tool.search_stories("Alice in Wonderland", language="en", limit=5)
        
        # Assertions
        self.assertIsInstance(results, list)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], 11)
        self.assertEqual(results[0]["title"], "Alice's Adventures in Wonderland")
        self.assertEqual(results[0]["authors"], ["Carroll, Lewis"])
    
    @patch('httpx.AsyncClient')
    async def test_search_empty_results(self, mock_client_class):
        """Test search with no results"""
        # Mock response with empty results
        mock_response = MagicMock()
        mock_response.json.return_value = {"results": []}
        mock_response.raise_for_status = MagicMock()
        
        # Mock client
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_response
        mock_client_class.return_value.__aenter__.return_value = mock_client
        
        # Test search
        results = await self.tool.search_stories("nonexistent book xyz123", language="en")
        
        # Assertions
        self.assertIsInstance(results, list)
        self.assertEqual(len(results), 0)
    
    @patch('httpx.AsyncClient')
    async def test_search_http_error(self, mock_client_class):
        """Test search with HTTP error"""
        # Mock client that raises HTTPStatusError
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.HTTPStatusError(
            "Not Found", request=MagicMock(), response=MagicMock()
        )
        mock_client_class.return_value.__aenter__.return_value = mock_client
        
        # Test that exception is raised
        with self.assertRaises(Exception) as context:
            await self.tool.search_stories("test")
        
        self.assertIn("Gutenberg API error", str(context.exception))
    
    @patch('httpx.AsyncClient')
    async def test_fetch_text_success(self, mock_client_class):
        """Test successful text fetching"""
        # Mock metadata response
        mock_metadata_response = MagicMock()
        mock_metadata_response.json.return_value = {
            "id": 11,
            "title": "Alice's Adventures in Wonderland",
            "formats": {
                "text/plain; charset=utf-8": "https://www.gutenberg.org/files/11/11-0.txt"
            }
        }
        mock_metadata_response.raise_for_status = MagicMock()
        
        # Mock text response
        mock_text_response = MagicMock()
        mock_text_response.text = "*** START OF PROJECT GUTENBERG EBOOK ***\nChapter 1\nAlice was beginning to get very tired..."
        mock_text_response.raise_for_status = MagicMock()
        
        # Mock client
        mock_client = AsyncMock()
        mock_client.get.side_effect = [mock_metadata_response, mock_text_response]
        mock_client_class.return_value.__aenter__.return_value = mock_client
        
        # Test fetch_text
        text = await self.tool.fetch_story_text(11)
        
        # Assertions
        self.assertIsInstance(text, str)
        self.assertIn("Alice", text)
        self.assertEqual(mock_client.get.call_count, 2)
    
    @patch('httpx.AsyncClient')
    async def test_fetch_text_no_format_available(self, mock_client_class):
        """Test fetch_text when no text format is available"""
        # Mock metadata response with no text formats
        mock_metadata_response = MagicMock()
        mock_metadata_response.json.return_value = {
            "id": 11,
            "formats": {
                "application/epub": "https://example.com/book.epub"
            }
        }
        mock_metadata_response.raise_for_status = MagicMock()
        
        # Mock client
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_metadata_response
        mock_client_class.return_value.__aenter__.return_value = mock_client
        
        # Test that exception is raised
        with self.assertRaises(Exception) as context:
            await self.tool.fetch_story_text(11)
        
        self.assertIn("No text format available", str(context.exception))
    
    def test_clean_text_removes_headers(self):
        """Test that clean_and_extract_story removes Gutenberg headers"""
        raw_text = """*** START OF THE PROJECT GUTENBERG EBOOK ALICE IN WONDERLAND ***
        
Title: Alice's Adventures in Wonderland
Author: Lewis Carroll

Chapter 1
Alice was beginning to get very tired of sitting by her sister on the bank, and of having nothing to do: once or twice she had peeped into the book her sister was reading, but it had no pictures or conversations in it, and what is the use of a book, thought Alice, without pictures or conversations?

*** END OF THE PROJECT GUTENBERG EBOOK ALICE IN WONDERLAND ***"""
        
        clean_text = asyncio.run(self.tool.clean_and_extract_story(raw_text, use_llm_fallback=False))
        
        # Assertions
        self.assertNotIn("START OF THE PROJECT GUTENBERG", clean_text)
        self.assertNotIn("END OF THE PROJECT GUTENBERG", clean_text)
        self.assertIn("Alice was beginning", clean_text)
    
    def test_clean_text_removes_metadata(self):
        """Test that clean_text removes metadata lines"""
        raw_text = """Title: Alice's Adventures in Wonderland
Author: Lewis Carroll
Release Date: January 1, 2000
Language: English

Chapter 1
Alice was beginning to get very tired of sitting by her sister on the bank, and of having nothing to do: once or twice she had peeped into the book her sister was reading, but it had no pictures or conversations in it."""
        
        clean_text = asyncio.run(self.tool.clean_and_extract_story(raw_text, use_llm_fallback=False))
        
        # Assertions
        self.assertNotIn("Title:", clean_text)
        self.assertNotIn("Author:", clean_text)
        self.assertNotIn("Release Date:", clean_text)
        self.assertIn("Alice was beginning", clean_text)
    
    def test_clean_text_removes_excessive_blank_lines(self):
        """Test that clean_text removes excessive blank lines"""
        raw_text = "Line 1\n\n\n\n\n\nLine 2"
        
        clean_text = asyncio.run(self.tool.clean_and_extract_story(raw_text))
        
        # Should have at most 2 consecutive newlines
        self.assertNotIn("\n\n\n", clean_text)
    
    def test_clean_text_empty_string(self):
        """Test clean_text with empty string"""
        result = asyncio.run(self.tool.clean_and_extract_story(""))
        self.assertEqual(result, "")
    
    def test_clean_text_preserves_content(self):
        """Test that clean_text preserves actual story content"""
        raw_text = """Chapter 1
Alice was beginning to get very tired of sitting by her sister on the bank, and of having nothing to do: once or twice she had peeped into the book her sister was reading, but it had no pictures or conversations in it."""
        
        clean_text = asyncio.run(self.tool.clean_and_extract_story(raw_text))
        
        # Should preserve the actual content
        self.assertIn("Alice was beginning", clean_text)
        self.assertIn("Chapter 1", clean_text)
    
    @patch('httpx.AsyncClient')
    async def test_search_and_fetch_story_success(self, mock_client_class):
        """Test search_and_fetch_story convenience method"""
        # Mock search response
        mock_search_response = MagicMock()
        mock_search_response.json.return_value = {
            "results": [
                {
                    "id": 11,
                    "title": "Alice's Adventures in Wonderland",
                    "authors": [{"name": "Carroll, Lewis"}],
                    "formats": {
                        "text/plain; charset=utf-8": "https://www.gutenberg.org/files/11/11-0.txt"
                    }
                }
            ]
        }
        mock_search_response.raise_for_status = MagicMock()
        
        # Mock metadata response
        mock_metadata_response = MagicMock()
        mock_metadata_response.json.return_value = {
            "id": 11,
            "formats": {
                "text/plain; charset=utf-8": "https://www.gutenberg.org/files/11/11-0.txt"
            }
        }
        mock_metadata_response.raise_for_status = MagicMock()
        
        # Mock text response
        mock_text_response = MagicMock()
        mock_text_response.text = "Chapter 1\nAlice was beginning to get very tired..."
        mock_text_response.raise_for_status = MagicMock()
        
        # Mock client
        mock_client = AsyncMock()
        mock_client.get.side_effect = [mock_search_response, mock_metadata_response, mock_text_response]
        mock_client_class.return_value.__aenter__.return_value = mock_client
        
        # Test search_and_fetch_story
        story = await self.tool.search_and_fetch_story("Alice", max_length=100)
        
        # Assertions
        self.assertIsNotNone(story)
        self.assertEqual(story["book_id"], 11)
        self.assertEqual(story["title"], "Alice's Adventures in Wonderland")
        self.assertIn("text", story)
        self.assertIn("length", story)
    
    @patch('httpx.AsyncClient')
    async def test_search_and_fetch_story_no_results(self, mock_client_class):
        """Test search_and_fetch_story with no search results"""
        # Mock empty search response
        mock_search_response = MagicMock()
        mock_search_response.json.return_value = {"results": []}
        mock_search_response.raise_for_status = MagicMock()
        
        # Mock client
        mock_client = AsyncMock()
        mock_client.get.return_value = mock_search_response
        mock_client_class.return_value.__aenter__.return_value = mock_client
        
        # Test search_and_fetch_story
        story = await self.tool.search_and_fetch_story("nonexistent")
        
        # Assertions
        self.assertIsNone(story)


# Helper function to run async tests
def run_async_test(test_func):
    """Helper to run async test methods"""
    def wrapper(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(test_func(self))
        finally:
            loop.close()
    return wrapper


# Convert async test methods to sync
for attr_name in dir(TestGutenbergTool):
    attr = getattr(TestGutenbergTool, attr_name)
    if attr_name.startswith('test_') and asyncio.iscoroutinefunction(attr):
        setattr(TestGutenbergTool, attr_name, run_async_test(attr))


if __name__ == "__main__":
    import httpx
    
    print("=" * 60)
    print("Unit Tests for Gutenberg Tool")
    print("=" * 60)
    print()
    
    unittest.main(verbosity=2)






