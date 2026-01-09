"""
Gutenberg Tool - MCP-Compliant Tool for Project Gutenberg
Provides access to Project Gutenberg books and stories
"""

import httpx
import re
import logging
from typing import List, Dict, Optional
from urllib.parse import quote
from config import OLLAMA_BASE_URL, OLLAMA_MODEL

try:
    from gutenberg_cleaner import super_cleaner
    # gutenberg-cleaner requires NLTK, so ensure it's available
    import nltk
    # Download required NLTK data if not available
    try:
        nltk.data.find('tokenizers/punkt_tab')
    except LookupError:
        logging.info("[GUTENBERG] Downloading required NLTK data (punkt_tab)...")
        try:
            nltk.download('punkt_tab', quiet=True)
            logging.info("[GUTENBERG] NLTK data downloaded successfully")
        except Exception as nltk_err:
            logging.warning(f"[GUTENBERG] Failed to download NLTK data: {str(nltk_err)}")
            raise
    GUTENBERG_CLEANER_AVAILABLE = True
except ImportError as e:
    GUTENBERG_CLEANER_AVAILABLE = False
    logging.warning(f"[GUTENBERG] gutenberg-cleaner library not available: {str(e)}. Using fallback cleaning method.")
except Exception as e:
    GUTENBERG_CLEANER_AVAILABLE = False
    logging.warning(f"[GUTENBERG] Failed to initialize gutenberg-cleaner: {str(e)}. Using fallback cleaning method.")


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
                # Prefer plain text formats, avoid HTML/EPUB
                download_url = None
                preferred_formats = [
                    format_type,  # User requested format
                    "text/plain; charset=utf-8",
                    "text/plain",
                    "text/plain; charset=us-ascii",
                ]
                
                for fmt in preferred_formats:
                    if fmt in formats:
                        download_url = formats[fmt]
                        logging.debug(f"[GUTENBERG] Using format: {fmt}")
                        break
                
                # If no preferred format found, try any text format (but avoid HTML/EPUB)
                if not download_url:
                    for key, url in formats.items():
                        if ("text/plain" in key or "txt" in key.lower()) and "html" not in key.lower() and "epub" not in key.lower():
                            download_url = url
                            logging.debug(f"[GUTENBERG] Using fallback format: {key}")
                            break
                
                if not download_url:
                    raise Exception(f"No text format available for book {book_id}")
                
                logging.info(f"[GUTENBERG] Download URL: {download_url[:100]}...")
                
                # Fetch the book text (follow redirects)
                text_response = await client.get(download_url, follow_redirects=True)
                text_response.raise_for_status()
                
                # Check content type to ensure we got text, not HTML
                content_type = text_response.headers.get('content-type', '').lower()
                if 'html' in content_type:
                    logging.warning(f"[GUTENBERG] Got HTML content instead of text for book {book_id}")
                    # Try to find a better format
                    for key, url in formats.items():
                        if "text/plain" in key and "html" not in key.lower():
                            logging.info(f"[GUTENBERG] Retrying with format: {key}")
                            text_response = await client.get(url, follow_redirects=True)
                            text_response.raise_for_status()
                            break
                
                # Try to decode as UTF-8, fallback to latin-1
                try:
                    raw_text = text_response.text
                except UnicodeDecodeError:
                    raw_text = text_response.content.decode('latin-1')
                
                # Validate we got actual book content (not just a notice page)
                if len(raw_text) < 500:
                    logging.warning(f"[GUTENBERG] Fetched text is very short ({len(raw_text)} chars), might be wrong page")
                
                # Check if we got HTML content (shouldn't happen with text/plain, but check anyway)
                if raw_text.strip().startswith('<!DOCTYPE') or raw_text.strip().startswith('<html'):
                    logging.warning(f"[GUTENBERG] Got HTML content instead of plain text for book {book_id}")
                    raise Exception(f"Got HTML content instead of plain text for book {book_id}")
                
                logging.info(f"[GUTENBERG] Successfully fetched {len(raw_text)} characters of raw text")
                return raw_text
                
        except httpx.RequestError as e:
            raise Exception(f"Failed to fetch book text: {str(e)}")
        except httpx.HTTPStatusError as e:
            raise Exception(f"Gutenberg API error: {str(e)}")
        except Exception as e:
            raise Exception(f"Error fetching book text: {str(e)}")
    
    async def clean_and_extract_story(self, raw_text: str, use_llm_fallback: bool = True, user_prompt: str = None) -> str:
        """
        Clean raw Gutenberg text by removing headers, footers, and metadata.
        Uses gutenberg-cleaner library for robust cleaning, with LLM fallback for story selection from collections.
        If the text contains multiple stories, LLM will select the most appropriate one.
        
        Args:
            raw_text: Raw text from Gutenberg
            use_llm_fallback: If True, use LLM cleaning when library fails or for collections (default: True)
            user_prompt: User's original request (used to select story from collections)
            
        Returns:
            Cleaned text with headers/footers removed, only story content (max 5000 chars)
        """
        if not raw_text:
            return ""
        
        # First, try using gutenberg-cleaner library if available
        if GUTENBERG_CLEANER_AVAILABLE:
            try:
                logging.info("[GUTENBERG] Using gutenberg-cleaner library for cleaning...")
                # Ensure NLTK data is available before calling super_cleaner
                try:
                    import nltk
                    nltk.data.find('tokenizers/punkt_tab')
                except (ImportError, LookupError):
                    # Try to download if missing
                    try:
                        import nltk
                        logging.info("[GUTENBERG] Downloading NLTK punkt_tab data...")
                        nltk.download('punkt_tab', quiet=True)
                        logging.info("[GUTENBERG] NLTK data downloaded successfully")
                    except Exception as nltk_err:
                        logging.warning(f"[GUTENBERG] NLTK data unavailable: {str(nltk_err)}. Falling back to manual cleaning.")
                        raise Exception(f"NLTK data required but unavailable: {str(nltk_err)}")
                
                cleaned_text = super_cleaner(raw_text)
                
                # Remove [deleted] markers and clean up excessive blank lines
                # The library marks removed content with [deleted], but we want clean text
                cleaned_text = re.sub(r'\[deleted\]', '', cleaned_text, flags=re.IGNORECASE)
                # Remove lines that are only [deleted] or whitespace
                lines = cleaned_text.split('\n')
                cleaned_lines = []
                for line in lines:
                    stripped = line.strip()
                    if stripped and stripped.lower() != '[deleted]':
                        cleaned_lines.append(line)
                cleaned_text = '\n'.join(cleaned_lines)
                # Remove excessive blank lines (more than 2 consecutive)
                cleaned_text = re.sub(r'\n{3,}', '\n\n', cleaned_text)
                # Remove leading/trailing whitespace
                cleaned_text = cleaned_text.strip()
                
                # Check if this looks like a collection of stories
                # If user_prompt is provided and we detect multiple stories, use LLM to select
                if user_prompt and len(cleaned_text) > 1000:
                    # Check for multiple ALL CAPS titles (story collection indicator)
                    title_pattern = r'^[A-Z][A-Z\s]{10,}$'
                    potential_titles = []
                    lines = cleaned_text.split('\n')
                    for i, line in enumerate(lines[:200]):  # Check first 200 lines
                        stripped = line.strip()
                        if len(stripped) > 10 and re.match(title_pattern, stripped) and len(stripped.split()) >= 2:
                            if not any(keyword in stripped.lower() for keyword in ['project gutenberg', 'copyright', 'license', 'ebook', 'start of', 'end of']):
                                potential_titles.append((i, stripped))
                    
                    is_collection = len(potential_titles) >= 2
                    
                    if is_collection:
                        logging.info(f"[GUTENBERG] Detected story collection ({len(potential_titles)} stories), using LLM to select appropriate story...")
                        # Use LLM to select the best story from the collection
                        llm_selected = await self.clean_with_llm(raw_text, user_prompt=user_prompt, timeout=60)
                        if llm_selected and len(llm_selected) > 100:
                            # Limit to 5000 characters
                            if len(llm_selected) > 5000:
                                llm_selected = llm_selected[:4997] + "..."
                            logging.info(f"[GUTENBERG] LLM selected story: {len(llm_selected)} characters")
                            return llm_selected
                
                # Library cleaning succeeded
                if cleaned_text and len(cleaned_text) > 100:
                    # Limit to 5000 characters
                    if len(cleaned_text) > 5000:
                        cleaned_text = cleaned_text[:4997] + "..."
                    logging.info(f"[GUTENBERG] Library cleaned text: {len(cleaned_text)} characters")
                    return cleaned_text
                else:
                    logging.warning("[GUTENBERG] Library cleaning returned empty or too short, falling back to manual cleaning...")
            except Exception as e:
                logging.warning(f"[GUTENBERG] Library cleaning failed: {str(e)}, falling back to manual cleaning...")
        
        # Fallback to manual cleaning if library is not available or failed
        text = raw_text
        
        # Strategy: Find content between START and END markers
        # This ensures we only get the actual book content, not legal notices
        
        # Find START marker (various patterns)
        start_patterns = [
            r'\*\*\* START OF (THE )?PROJECT GUTENBERG EBOOK.*?\*\*\*',
            r'\*\*\* START OF THIS PROJECT GUTENBERG EBOOK.*?\*\*\*',
            r'START OF (THE )?PROJECT GUTENBERG EBOOK',
            r'START OF THIS PROJECT GUTENBERG EBOOK',
        ]
        
        start_pos = -1
        for pattern in start_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
            if match:
                start_pos = match.end()
                break
        
        # Find END marker (various patterns)
        end_patterns = [
            r'\*\*\* END OF (THE )?PROJECT GUTENBERG EBOOK.*?\*\*\*',
            r'\*\*\* END OF THIS PROJECT GUTENBERG EBOOK.*?\*\*\*',
            r'END OF (THE )?PROJECT GUTENBERG EBOOK',
            r'END OF THIS PROJECT GUTENBERG EBOOK',
        ]
        
        end_pos = len(text)
        for pattern in end_patterns:
            match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
            if match:
                end_pos = match.start()
                break
        
        # Extract content between START and END markers
        if start_pos > 0 and end_pos > start_pos:
            text = text[start_pos:end_pos]
        elif start_pos > 0:
            # Only START marker found, take everything after it
            text = text[start_pos:]
        elif end_pos < len(text):
            # Only END marker found, take everything before it
            text = text[:end_pos]
        # If neither marker found, use full text but clean it
        
        # Remove Project Gutenberg legal notice and boilerplate that appears BEFORE START marker
        # This handles cases where legal notice is at the beginning
        legal_notice_patterns = [
            r'^.*?The Project Gutenberg eBook.*?www\.gutenberg\.org.*?(?=\*\*\*|START)',
            r'^.*?This eBook is for the use of anyone anywhere.*?www\.gutenberg\.org.*?(?=\*\*\*|START)',
            r'^.*?Project Gutenberg.*?License included.*?(?=\*\*\*|START)',
            r'^.*?Title:.*?Author:.*?Release Date:.*?Language:.*?Character set encoding:.*?(?=\*\*\*|START)',
            r'^.*?You may copy it.*?www\.gutenberg\.org.*?(?=\*\*\*|START)',
            r'^.*?This eBook is provided.*?www\.gutenberg\.org.*?(?=\*\*\*|START)',
        ]
        
        for pattern in legal_notice_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE | re.DOTALL)
        
        # Remove common Gutenberg metadata headers (lines starting with these)
        metadata_patterns = [
            r'^Title:.*$',
            r'^Author:.*$',
            r'^Release Date:.*$',
            r'^Posting Date:.*$',
            r'^Language:.*$',
            r'^Character set encoding:.*$',
            r'^Produced by:.*$',
            r'^End of Project Gutenberg.*$',
            r'^Project Gutenberg.*$',
            r'^The Project Gutenberg.*$',
            r'^This eBook is for.*$',
            r'^You may copy it.*$',
            r'^This eBook is provided.*$',
        ]
        
        for pattern in metadata_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE | re.MULTILINE)
        
        # Remove lines that are just URLs or website references
        text = re.sub(r'^https?://.*$', '', text, flags=re.MULTILINE)
        text = re.sub(r'www\.gutenberg\.org', '', text, flags=re.IGNORECASE)
        
        # Remove excessive blank lines (more than 2 consecutive)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        # Final validation: Check if we got actual story content or just boilerplate
        if len(text) < 100:
            # Text is too short, might be just metadata
            logging.warning(f"[GUTENBERG] Cleaned text too short ({len(text)} chars), might be metadata only")
            if use_llm_fallback:
                logging.info(f"[GUTENBERG] Attempting LLM-based cleaning as fallback...")
                llm_cleaned = await self.clean_with_llm(raw_text, user_prompt=user_prompt)
                if llm_cleaned and len(llm_cleaned) > 100:
                    return llm_cleaned
            return ""
        
        # Check if text is mostly legal notice (contains too many legal keywords)
        legal_keywords = [
            'license', 'copyright', 'gutenberg.org', 'terms of use', 
            'free of charge', 'project gutenberg', 'you may copy',
            'this ebook is for', 'provided by project gutenberg'
        ]
        legal_count = sum(1 for keyword in legal_keywords if keyword.lower() in text.lower())
        text_lower = text.lower()
        
        # If text has many legal keywords relative to its length, it's likely just a notice
        if legal_count >= 5 and len(text) < 5000:
            # Too many legal keywords = likely just legal notice
            logging.warning(f"[GUTENBERG] Text appears to be only legal notice ({legal_count} legal keywords, {len(text)} chars)")
            if use_llm_fallback:
                logging.info(f"[GUTENBERG] Attempting LLM-based cleaning as fallback...")
                llm_cleaned = await self.clean_with_llm(raw_text, user_prompt=user_prompt)
                if llm_cleaned and len(llm_cleaned) > 100:
                    return llm_cleaned
            return ""
        
        # Check if text starts with legal notice (common pattern)
        if text_lower.startswith('the project gutenberg') or text_lower.startswith('this ebook is for'):
            # Try to find actual content after legal notice
            # Look for chapter markers, story beginnings, etc.
            content_markers = [
                r'chapter\s+\d+',
                r'chapter\s+[ivxlcdm]+',
                r'^[A-Z][^.!?]{20,}',  # Sentence starting with capital
                r'once upon a time',
                r'in the beginning',
            ]
            
            found_content = False
            for marker in content_markers:
                if re.search(marker, text, flags=re.IGNORECASE | re.MULTILINE):
                    found_content = True
                    break
            
            if not found_content and len(text) < 2000:
                logging.warning(f"[GUTENBERG] Text appears to be only legal notice (no content markers found)")
                # Try LLM fallback if enabled
                if use_llm_fallback:
                    logging.info(f"[GUTENBERG] Attempting LLM-based cleaning as fallback...")
                    llm_cleaned = await self.clean_with_llm(raw_text, user_prompt=user_prompt)
                    if llm_cleaned and len(llm_cleaned) > 100:
                        return llm_cleaned
                return ""
        
        # Limit text size to 5000 characters (including truncation marker)
        if len(text) > 5000:
            text = text[:4997] + "..."  # 4997 + 3 = 5000
            logging.info(f"[GUTENBERG] Text truncated to 5000 characters")
        
        # Final validation: if result is suspicious, try LLM fallback
        if use_llm_fallback:
            # Check if result might still be mostly legal notice
            legal_keywords_in_result = sum(1 for keyword in legal_keywords if keyword.lower() in text.lower()[:1000])
            if legal_keywords_in_result >= 3 and len(text) < 3000:
                logging.warning(f"[GUTENBERG] Result may still contain legal notice, trying LLM fallback...")
                llm_cleaned = await self.clean_with_llm(raw_text, user_prompt=user_prompt)
                if llm_cleaned and len(llm_cleaned) > 100:
                    # Prefer LLM result if it's longer and has fewer legal keywords
                    llm_legal_count = sum(1 for keyword in legal_keywords if keyword.lower() in llm_cleaned.lower()[:1000])
                    if len(llm_cleaned) > len(text) * 0.5 and llm_legal_count < legal_keywords_in_result:
                        logging.info(f"[GUTENBERG] Using LLM-cleaned text (better quality)")
                        return llm_cleaned
        
        return text
    
    async def clean_with_llm(self, raw_text: str, user_prompt: str = None, timeout: int = 30) -> str:
        """
        Use LLM to extract and clean story content from raw Gutenberg text.
        If the text contains multiple stories (like a collection), the LLM will
        select the most appropriate story based on the user's prompt.
        This is used as a fallback when regex-based cleaning fails.
        
        Args:
            raw_text: Raw text from Gutenberg
            user_prompt: User's original request (used to select appropriate story from collections)
            timeout: Request timeout in seconds
        
        Returns:
            Cleaned story text (max 5000 characters)
        """
        try:
            # For collections, we need more text to find all stories
            # Limit input to LLM (first 50000 chars for collections, 30000 for single stories)
            if user_prompt:
                # Likely a collection - need more text to find all stories
                text_for_llm = raw_text[:50000] if len(raw_text) > 50000 else raw_text
            else:
                text_for_llm = raw_text[:30000] if len(raw_text) > 30000 else raw_text
            
            # Check if this looks like a collection of stories (multiple titles in ALL CAPS)
            # Pattern: Lines with ALL CAPS titles (3+ words, all uppercase)
            title_pattern = r'^[A-Z][A-Z\s]{10,}$'
            potential_titles = []
            lines = text_for_llm.split('\n')
            for i, line in enumerate(lines[:200]):  # Check first 200 lines
                stripped = line.strip()
                if len(stripped) > 10 and re.match(title_pattern, stripped) and len(stripped.split()) >= 2:
                    # Check if it's not a legal notice keyword
                    if not any(keyword in stripped.lower() for keyword in ['project gutenberg', 'copyright', 'license', 'ebook', 'start of', 'end of']):
                        potential_titles.append((i, stripped))
            
            is_collection = len(potential_titles) >= 2
            
            if is_collection and user_prompt:
                # This is a collection - ask LLM to select the best story
                prompt = f"""You are analyzing a Project Gutenberg text that contains a collection of multiple stories.

User's request: "{user_prompt}"

Your task:
1. First, identify ALL individual stories in the text by finding their titles (typically in ALL CAPS, like "THE FIR TREE", "LITTLE TUK", "THE UGLY DUCKLING", etc.)
2. From the list of available stories, select the ONE story whose title and content best matches the user's request
3. Extract ONLY that selected story completely, removing:
   - Legal notices and copyright information
   - Project Gutenberg headers and footers
   - START/END markers
   - Website URLs and references
   - All other stories in the collection
   - Any metadata, table of contents, or preface

IMPORTANT: 
- Look for story titles in ALL CAPS format
- Match keywords from the user's request to story titles (e.g., "duck" → "THE UGLY DUCKLING", "tree" → "THE FIR TREE")
- Return the COMPLETE selected story from its title to its end
- Do NOT include any other stories

Raw Gutenberg text:
---
{text_for_llm}
---

Return ONLY the complete text of the selected story. Start with the story's title and include the full story content. Do not include explanations:"""
            else:
                # Single story or no user prompt - just extract story content
                prompt = f"""Extract only the actual story content from this Project Gutenberg text.

Remove ALL of the following:
- Legal notices and copyright information
- Project Gutenberg headers and footers
- Metadata (Title, Author, Release Date, etc.)
- START/END markers
- Website URLs and references
- Any text before the actual story begins
- Any text after the story ends

Keep ONLY the actual story/book content.

Raw Gutenberg text:
---
{text_for_llm}
---

Extract and return ONLY the story content. Do not include any explanations, just the story text:"""

            messages = [
                {
                    "role": "system",
                    "content": "You are a text extraction assistant. Extract only story content from Project Gutenberg text, removing all legal notices and metadata. If multiple stories exist, select the one that best matches the user's request."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
            
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": messages,
                        "stream": False
                    }
                )
                response.raise_for_status()
                ollama_response = response.json()
                cleaned_text = ollama_response.get("message", {}).get("content", "").strip()
                
                # If LLM added explanation, try to extract just the story
                if cleaned_text and ("SELECTED STORY" in cleaned_text.upper() or "FOLLOWING IS" in cleaned_text.upper()):
                    # Try to find where the actual story starts
                    lines = cleaned_text.split('\n')
                    story_start = 0
                    for i, line in enumerate(lines):
                        # Look for ALL CAPS title (likely the story title)
                        if len(line.strip()) > 5 and line.strip().isupper() and len(line.strip().split()) >= 2:
                            story_start = i
                            break
                    if story_start > 0:
                        cleaned_text = '\n'.join(lines[story_start:])
                        logging.info(f"[GUTENBERG] Removed LLM explanation, starting from line {story_start}")
                
                # Limit to 5000 characters (including truncation marker)
                if len(cleaned_text) > 5000:
                    cleaned_text = cleaned_text[:4997] + "..."  # 4997 + 3 = 5000
                
                logging.info(f"[GUTENBERG] LLM cleaned text: {len(cleaned_text)} characters")
                if is_collection:
                    logging.info(f"[GUTENBERG] Selected story from collection based on user prompt")
                return cleaned_text
                
        except Exception as e:
            logging.warning(f"[GUTENBERG] LLM cleaning failed: {str(e)}")
            # Return empty string to indicate failure
            return ""
    
    async def search_and_fetch_story(self, query: str, language: str = "en", 
                                     max_length: Optional[int] = None, user_prompt: str = None) -> Optional[Dict]:
        """
        Convenience method: Search for a story and fetch its text
        
        Args:
            query: Search query
            language: Language code
            max_length: Maximum length of text to return (None for full text)
            user_prompt: User's original request (used to select story from collections)
            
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
                    
                    # Clean the text (pass user_prompt for story selection from collections)
                    clean_text = await self.clean_and_extract_story(raw_text, use_llm_fallback=True, user_prompt=user_prompt or query)
                    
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






