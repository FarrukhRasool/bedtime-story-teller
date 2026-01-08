"""
Ollama Function Calling Tools for Gutenberg
Defines Gutenberg tools that can be called by Ollama LLM
"""

from typing import List, Dict, Any
from services.gutenberg_tool import GutenbergTool


class OllamaTools:
    """Ollama function calling tool definitions for Gutenberg"""
    
    @staticmethod
    def get_gutenberg_tools() -> List[Dict[str, Any]]:
        """
        Get Gutenberg tools as Ollama function calling format.
        Returns list of tool definitions in Ollama's JSON Schema format.
        """
        return [
            {
                "type": "function",
                "function": {
                    "name": "gutenberg_search_stories",
                    "description": "Search for books and stories in Project Gutenberg library. Use this when the user asks for classic stories, fairy tales, famous books, or public domain literature.",
                    "parameters": {
                        "type": "object",
                        "required": ["query"],
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Search query - can be book title, author name, or keywords (e.g., 'fairy tale', 'Alice in Wonderland', 'Grimm')"
                            },
                            "language": {
                                "type": "string",
                                "description": "Language code (default: 'en')",
                                "default": "en"
                            },
                            "limit": {
                                "type": "integer",
                                "description": "Maximum number of results to return (default: 5)",
                                "default": 5,
                                "minimum": 1,
                                "maximum": 10
                            }
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "gutenberg_fetch_story_text",
                    "description": "Fetch the full text of a book from Project Gutenberg by its book ID. Use this after searching to get the actual story content.",
                    "parameters": {
                        "type": "object",
                        "required": ["book_id"],
                        "properties": {
                            "book_id": {
                                "type": "integer",
                                "description": "The Gutenberg book ID (obtained from search_stories results)"
                            },
                            "format_type": {
                                "type": "string",
                                "description": "Format to fetch (default: 'txt.utf-8')",
                                "default": "txt.utf-8",
                                "enum": ["txt.utf-8", "txt", "html", "epub"]
                            }
                        }
                    }
                }
            }
        ]
    
    @staticmethod
    async def execute_tool_call(
        tool_name: str,
        arguments: Dict[str, Any],
        gutenberg_tool: GutenbergTool = None
    ) -> Dict[str, Any]:
        """
        Execute a tool call from Ollama.
        
        Args:
            tool_name: Name of the tool to execute
            arguments: Arguments for the tool
            gutenberg_tool: Optional GutenbergTool instance (creates new if None)
        
        Returns:
            Dictionary with tool execution result
        """
        should_close = False
        if gutenberg_tool is None:
            gutenberg_tool = GutenbergTool(timeout=30)
            should_close = True
        
        try:
            if tool_name == "gutenberg_search_stories":
                query = arguments.get("query", "")
                language = arguments.get("language", "en")
                limit = arguments.get("limit", 5)
                
                if not query:
                    return {
                        "error": "Query parameter is required",
                        "tool": tool_name
                    }
                
                results = await gutenberg_tool.search_stories(
                    query=query,
                    language=language,
                    limit=limit
                )
                
                return {
                    "tool": tool_name,
                    "result": results,
                    "count": len(results)
                }
            
            elif tool_name == "gutenberg_fetch_story_text":
                book_id = arguments.get("book_id")
                format_type = arguments.get("format_type", "txt.utf-8")
                
                if book_id is None:
                    return {
                        "error": "book_id parameter is required",
                        "tool": tool_name
                    }
                
                raw_text = await gutenberg_tool.fetch_story_text(
                    book_id=book_id,
                    format_type=format_type
                )
                
                # Clean the text (with LLM fallback)
                clean_text = await gutenberg_tool.clean_and_extract_story(raw_text, use_llm_fallback=True)
                
                # Limit length for response
                if len(clean_text) > 10000:
                    clean_text = clean_text[:10000] + "..."
                
                return {
                    "tool": tool_name,
                    "book_id": book_id,
                    "text_length": len(clean_text),
                    "text_preview": clean_text[:500] + "..." if len(clean_text) > 500 else clean_text,
                    "full_text": clean_text
                }
            
            else:
                return {
                    "error": f"Unknown tool: {tool_name}",
                    "tool": tool_name
                }
        
        except Exception as e:
            return {
                "error": str(e),
                "tool": tool_name
            }
        finally:
            if should_close:
                await gutenberg_tool.close()
    
    @staticmethod
    def format_tool_result_for_llm(tool_result: Dict[str, Any]) -> str:
        """
        Format tool execution result as a string for LLM context.
        
        Args:
            tool_result: Result from execute_tool_call()
        
        Returns:
            Formatted string for LLM
        """
        if "error" in tool_result:
            return f"Tool {tool_result.get('tool')} error: {tool_result.get('error')}"
        
        tool_name = tool_result.get("tool", "unknown")
        
        if tool_name == "gutenberg_search_stories":
            results = tool_result.get("result", [])
            if not results:
                return "No books found matching the search query."
            
            formatted = f"Found {len(results)} book(s):\n"
            for i, book in enumerate(results, 1):
                formatted += f"{i}. {book.get('title', 'Unknown')} by {', '.join(book.get('authors', []))} (ID: {book.get('id')})\n"
            
            return formatted
        
        elif tool_name == "gutenberg_fetch_story_text":
            text_preview = tool_result.get("text_preview", "")
            book_id = tool_result.get("book_id", "unknown")
            text_length = tool_result.get("text_length", 0)
            
            return f"Fetched story from book ID {book_id} ({text_length} characters):\n\n{text_preview}"
        
        return str(tool_result)





