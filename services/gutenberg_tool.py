"""
Gutenberg Tool - MCP-Compliant Tool for Project Gutenberg
Provides access to Project Gutenberg books and stories
"""

import httpx
import re
from typing import List, Dict, Optional
from urllib.parse import quote


class GutenbergTool:
    """
    MCP-Compliant tool for accessing Project Gutenberg books.
    Uses Gutendex API (https://gutendex.com/) for metadata and search,
    and Project Gutenberg mirrors for fetching book text.
    """
    
    GUTENDEX_BASE_URL = "https://gutendex.com"
    GUTENBERG_MIRRORS = [
        "https://www.gutenberg.org",
        "https://gutenberg.pglaf.org",
        "https://gutenberg.readingroo.ms"
    ]
    
    def __init__(self, timeout: int = 30):
        """
        Initialize Gutenberg Tool
        
        Args:
            timeout: Request timeout in seconds
        """
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)
    
    async def search_stories(self, query: str, language: str = "en", limit: int = 10) -> List[Dict]:
        """
        Search for books in Project Gutenberg
        
        Args:
            query: Search query (title, author, or keywords)
            language: Language code (default: "en")
            limit: Maximum number of results to return
            
        Returns:
            List of book dictionaries with metadata
        """
        try:
            # Encode query for URL
            encoded_query = quote(query)
            
            # Search using Gutendex API
            url = f"{self.GUTENDEX_BASE_URL}/books/?search={encoded_query}&languages={language}"
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()
                
                results = []
                for book in data.get("results", [])[:limit]:
                    book_info = {
                        "id": book.get("id"),
                        "title": book.get("title", ""),
                        "authors": [author.get("name", "") for author in book.get("authors", [])],
                        "subjects": book.get("subjects", []),
                        "bookshelves": book.get("bookshelves", []),
                        "download_count": book.get("download_count", 0),
                        "formats": book.get("formats", {}),
                        "language": language
                    }
                    results.append(book_info)
                
                return results
                
        except httpx.RequestError as e:
            raise Exception(f"Failed to search Gutenberg: {str(e)}")
        except httpx.HTTPStatusError as e:
            raise Exception(f"Gutenberg API error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error searching Gutenberg: {str(e)}")
    
    async def fetch_story_text(self, book_id: int, format_type: str = "txt.utf-8") -> str:
        """
        Fetch raw text of a book from Project Gutenberg
        
        Args:
            book_id: Gutenberg book ID
            format_type: Format to fetch (default: "txt.utf-8")
                        Options: "txt.utf-8", "txt", "html", "epub"
        
        Returns:
            Raw text content of the book
        """
        try:
            # First, get book metadata to find download links
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Get book info from Gutendex
                metadata_url = f"{self.GUTENDEX_BASE_URL}/books/{book_id}/"
                metadata_response = await client.get(metadata_url)
                metadata_response.raise_for_status()
                book_data = metadata_response.json()
                
                formats = book_data.get("formats", {})
                
                # Try to find the requested format
                download_url = None
                if format_type in formats:
                    download_url = formats[format_type]
                elif "text/plain" in formats:
                    download_url = formats["text/plain"]
                elif "text/plain; charset=utf-8" in formats:
                    download_url = formats["text/plain; charset=utf-8"]
                else:
                    # Try to find any text format
                    for key, url in formats.items():
                        if "text/plain" in key or "txt" in key.lower():
                            download_url = url
                            break
                
                if not download_url:
                    raise Exception(f"No text format available for book {book_id}")
                
                # Fetch the book text (follow redirects)
                text_response = await client.get(download_url, follow_redirects=True)
                text_response.raise_for_status()
                
                # Try to decode as UTF-8, fallback to latin-1
                try:
                    raw_text = text_response.text
                except UnicodeDecodeError:
                    raw_text = text_response.content.decode('latin-1')
                
                return raw_text
                
        except httpx.RequestError as e:
            raise Exception(f"Failed to fetch book text: {str(e)}")
        except httpx.HTTPStatusError as e:
            raise Exception(f"Gutenberg API error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error fetching book text: {str(e)}")
    
    def clean_and_extract_story(self, raw_text: str) -> str:
        """
        Clean raw Gutenberg text by removing headers, footers, and metadata
        
        Args:
            raw_text: Raw text from Gutenberg
            
        Returns:
            Cleaned text with headers/footers removed
        """
        if not raw_text:
            return ""
        
        text = raw_text
        
        # Remove Project Gutenberg header (common patterns)
        # Pattern 1: "*** START OF THE PROJECT GUTENBERG EBOOK ... ***"
        text = re.sub(
            r'\*\*\* START OF (THE )?PROJECT GUTENBERG EBOOK.*?\*\*\*',
            '',
            text,
            flags=re.IGNORECASE | re.DOTALL
        )
        
        # Pattern 2: "*** START OF THIS PROJECT GUTENBERG EBOOK ... ***"
        text = re.sub(
            r'\*\*\* START OF THIS PROJECT GUTENBERG EBOOK.*?\*\*\*',
            '',
            text,
            flags=re.IGNORECASE | re.DOTALL
        )
        
        # Remove Project Gutenberg footer (common patterns)
        # Pattern 1: "*** END OF THE PROJECT GUTENBERG EBOOK ... ***"
        text = re.sub(
            r'\*\*\* END OF (THE )?PROJECT GUTENBERG EBOOK.*?\*\*\*',
            '',
            text,
            flags=re.IGNORECASE | re.DOTALL
        )
        
        # Pattern 2: "*** END OF THIS PROJECT GUTENBERG EBOOK ... ***"
        text = re.sub(
            r'\*\*\* END OF THIS PROJECT GUTENBERG EBOOK.*?\*\*\*',
            '',
            text,
            flags=re.IGNORECASE | re.DOTALL
        )
        
        # Remove common Gutenberg metadata headers
        # Remove lines like "Title: ...", "Author: ...", "Release Date: ..."
        text = re.sub(
            r'^(Title|Author|Release Date|Posting Date|Language|Character set encoding|Produced by|End of Project Gutenberg|Project Gutenberg).*?$',
            '',
            text,
            flags=re.IGNORECASE | re.MULTILINE
        )
        
        # Remove excessive blank lines (more than 2 consecutive)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        return text
    
    async def search_and_fetch_story(self, query: str, language: str = "en", 
                                     max_length: Optional[int] = None) -> Optional[Dict]:
        """
        Convenience method: Search for a story and fetch its text
        
        Args:
            query: Search query
            language: Language code
            max_length: Maximum length of text to return (None for full text)
            
        Returns:
            Dictionary with book info and cleaned text, or None if not found
        """
        try:
            # Search for books
            results = await self.search_stories(query, language, limit=5)
            
            if not results:
                return None
            
            # Try to find a suitable story (prefer shorter works for bedtime stories)
            for book in results:
                try:
                    # Fetch the text
                    raw_text = await self.fetch_story_text(book["id"])
                    
                    # Clean the text
                    clean_text = self.clean_and_extract_story(raw_text)
                    
                    # If max_length specified, truncate
                    if max_length and len(clean_text) > max_length:
                        clean_text = clean_text[:max_length] + "..."
                    
                    return {
                        "book_id": book["id"],
                        "title": book["title"],
                        "authors": book["authors"],
                        "text": clean_text,
                        "length": len(clean_text)
                    }
                except Exception:
                    # If this book fails, try the next one
                    continue
            
            return None
            
        except Exception as e:
            raise Exception(f"Error in search_and_fetch_story: {str(e)}")
    
    async def close(self):
        """Close the HTTP client"""
        if hasattr(self, 'client'):
            await self.client.aclose()


# Convenience function for synchronous usage
def create_gutenberg_tool(timeout: int = 30) -> GutenbergTool:
    """Create a GutenbergTool instance"""
    return GutenbergTool(timeout=timeout)




