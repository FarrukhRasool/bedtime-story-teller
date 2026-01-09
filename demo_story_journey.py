#!/usr/bin/env python3
"""
Bedtime Story Journey Demo Script
Demonstrates the complete end-to-end journey from user prompt to story delivery
Shows each step with detailed console output

Usage:
    python demo_story_journey.py

Requirements:
    - Ollama running on localhost:9000 (or set OLLAMA_BASE_URL)
    - Dependencies: httpx, pydantic (for services)
    - No database required (uses hard-coded demo user)

The script will:
    1. Ask for a bedtime story prompt
    2. Create a structured Story Intent
    3. Use LLM reasoning to decide story source (GUTENBERG/AI/HYBRID)
    4. Generate the story based on the decision
    5. Display the complete story

Example prompts:
    - "Tell me a story about a brave princess"
    - "I want to hear Alice in Wonderland"
    - "Tell me a classic fairy tale"
    - "Tell me a bedtime story about magic and adventure"
"""

import asyncio
import sys
import os
from datetime import datetime
from typing import Optional

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Create a mock database module to avoid sqlalchemy dependency
# This needs to be done BEFORE importing services that use database.User
class MockUser:
    """Mock User class - no database needed"""
    def __init__(self):
        self.id = 1
        self.username = "test_730395"
        self.display_name = "Test User"  # You can change this if you know the actual name
        self.age = 7  # You can change this if you know the actual age
        self.favorite_themes = "adventure, magic, animals"  # You can change this if you know the actual themes

# Monkey-patch modules to avoid sqlalchemy dependency
import sys
import types

# Create a mock sqlalchemy module
mock_sqlalchemy = types.ModuleType('sqlalchemy')
mock_sqlalchemy_orm = types.ModuleType('sqlalchemy.orm')
mock_sqlalchemy_orm.Session = type('Session', (), {})  # Dummy Session class
mock_sqlalchemy.orm = mock_sqlalchemy_orm
sys.modules['sqlalchemy'] = mock_sqlalchemy
sys.modules['sqlalchemy.orm'] = mock_sqlalchemy_orm

# Create a mock database module
mock_database = types.ModuleType('database')
mock_database.User = MockUser
# Add dummy Conversation and Message classes for ConversationService
mock_database.Conversation = type('Conversation', (), {})
mock_database.Message = type('Message', (), {})
sys.modules['database'] = mock_database

from models.schemas import StoryIntent
# Import services directly to avoid __init__.py which imports ConversationService (needs sqlalchemy)
from services.story_service import StoryService
from services.story_planning_service import StoryPlanningService
from services.gutenberg_tool import GutenbergTool
from config import OLLAMA_BASE_URL, OLLAMA_MODEL

# ANSI color codes for console output
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    END = '\033[0m'
    SEPARATOR = '\033[90m'


def print_header(text: str):
    """Print a formatted header"""
    print(f"\n{Colors.BOLD}{Colors.HEADER}{'='*80}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.HEADER}{text.center(80)}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.HEADER}{'='*80}{Colors.END}\n")


def print_step(step_num: int, title: str):
    """Print a step header"""
    print(f"\n{Colors.BOLD}{Colors.CYAN}┌─ STEP {step_num}: {title}{Colors.END}")
    print(f"{Colors.CYAN}│{Colors.END}")


def print_substep(text: str, indent: int = 1):
    """Print a substep"""
    indent_str = "│" * indent
    print(f"{Colors.CYAN}{indent_str}{Colors.END} {text}")


def print_info(text: str, indent: int = 1):
    """Print informational text"""
    indent_str = "│" * indent
    print(f"{Colors.CYAN}{indent_str}{Colors.END} {Colors.GREEN}ℹ{Colors.END} {text}")


def print_decision(text: str, indent: int = 1):
    """Print a decision"""
    indent_str = "│" * indent
    print(f"{Colors.CYAN}{indent_str}{Colors.END} {Colors.YELLOW}→{Colors.END} {Colors.BOLD}{text}{Colors.END}")


def print_success(text: str, indent: int = 1):
    """Print success message"""
    indent_str = "│" * indent
    print(f"{Colors.CYAN}{indent_str}{Colors.END} {Colors.GREEN}✓{Colors.END} {text}")


def print_warning(text: str, indent: int = 1):
    """Print warning message"""
    indent_str = "│" * indent
    print(f"{Colors.CYAN}{indent_str}{Colors.END} {Colors.YELLOW}⚠{Colors.END} {text}")


def print_error(text: str, indent: int = 1):
    """Print error message"""
    indent_str = "│" * indent
    print(f"{Colors.CYAN}{indent_str}{Colors.END} {Colors.RED}✗{Colors.END} {text}")


def print_data(label: str, value: str, indent: int = 1):
    """Print labeled data"""
    indent_str = "│" * indent
    print(f"{Colors.CYAN}{indent_str}{Colors.END} {Colors.BLUE}{label}:{Colors.END} {value}")


def print_separator():
    """Print a separator line"""
    print(f"{Colors.SEPARATOR}{'─'*80}{Colors.END}")


def get_demo_user() -> MockUser:
    """Get demo user - simple hard-coded user, no database needed"""
    return MockUser()


async def check_ollama_connection():
    """Check if Ollama is running"""
    try:
        import httpx
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
            response.raise_for_status()
            return True
    except Exception as e:
        print_error(f"Ollama connection failed: {str(e)}")
        print_info(f"Please ensure Ollama is running on {OLLAMA_BASE_URL}")
        return False


async def demo_story_journey(user_prompt: str):
    """Demonstrate the complete story journey"""
    
    print_header("🌙 BEDTIME STORY JOURNEY DEMO ✨")
    
    # Get demo user (hard-coded, no database needed)
    print_info("Loading user...")
    user = get_demo_user()
    
    print_success(f"Found user: {user.display_name}")
    print_data("User", f"{user.display_name} (age {user.age})")
    print_data("Username", user.username)
    print_data("Favorite Themes", user.favorite_themes or "None")
    
    # Check Ollama connection
    print_info("Checking Ollama connection...")
    if not await check_ollama_connection():
        print_error("Cannot proceed without Ollama connection")
        return
    print_success(f"Ollama is running on {OLLAMA_BASE_URL}")
    print_data("Model", OLLAMA_MODEL)
    
    print_data("User Prompt", user_prompt)
    print_separator()
    
    # ============================================================================
    # STEP 1: Create Story Intent
    # ============================================================================
    print_step(1, "CREATE STORY INTENT")
    print_substep("Analyzing user prompt and creating structured intent...")
    
    story_intent = StoryService.create_story_intent(
        user=user,
        raw_prompt=user_prompt,
        story_type=None,
        mood=None,
        length_preference=None,
        requires_famous_story=False,
        personalization=None
    )
    
    print_success("Story Intent created")
    print_data("User Age", str(story_intent.user_age))
    print_data("Display Name", story_intent.user_display_name)
    print_data("Favorite Themes", ", ".join(story_intent.favorite_themes) if story_intent.favorite_themes else "None")
    print_data("Raw Prompt", story_intent.raw_prompt)
    print_data("Requires Famous Story", str(story_intent.requires_famous_story))
    print_data("Personalization", str(story_intent.personalization))
    
    # Show the generated prompt
    llm_prompt = StoryService.intent_to_prompt(story_intent)
    print_info("Generated LLM Prompt:")
    print(f"{Colors.CYAN}││{Colors.END} {Colors.SEPARATOR}{llm_prompt[:200]}...{Colors.END}")
    
    print_separator()
    
    # ============================================================================
    # STEP 2: LLM Reasoning - Story Planning
    # ============================================================================
    print_step(2, "LLM REASONING - STORY PLANNING")
    print_substep("Sending request to LLM for story source decision...")
    print_data("LLM Endpoint", f"{OLLAMA_BASE_URL}/api/chat")
    print_data("Model", OLLAMA_MODEL)
    
    try:
        planning_result = await StoryPlanningService.decide_story_plan(
            user=user,
            user_request=user_prompt,
            story_intent=story_intent
        )
        
        print_success("LLM reasoning completed")
        print_decision(f"Desired Source: {planning_result['desired_source']}")
        print_data("Use Gutenberg Tool", str(planning_result['use_gutenberg_tool']))
        print_data("Reason", planning_result['reason'])
        
        story_source = planning_result['desired_source']
        
    except Exception as e:
        print_warning(f"LLM reasoning failed: {str(e)}")
        print_info("Falling back to decision policy...")
        
        from services.decision_policy import decide_story_source
        intent_dict = story_intent.to_dict()
        story_source = decide_story_source(intent_dict)
        print_decision(f"Fallback Decision: {story_source}")
    
    print_separator()
    
    # ============================================================================
    # STEP 3: Story Generation Based on Source
    # ============================================================================
    print_step(3, f"STORY GENERATION - {story_source}")
    
    # Prepare messages for story generation
    messages = [
        {
            "role": "system",
            "content": "You are a magical bedtime story teller."
        },
        {
            "role": "user",
            "content": llm_prompt
        }
    ]
    
    # Initialize story variable
    story = None
    
    if story_source == "GUTENBERG":
        print_substep("Generating story from Project Gutenberg...")
        print_info("This will involve:")
        print_info("  1. Searching Gutenberg for matching books")
        print_info("  2. Fetching the book text")
        print_info("  3. Cleaning and extracting the story")
        print_info("  4. Returning the exact story (no adaptation)")
        
        try:
            # Show detailed Gutenberg steps
            print_substep("Step 3.1: Searching Gutenberg database...")
            gutenberg = GutenbergTool(timeout=30)
            
            try:
                search_results = await gutenberg.search_stories(
                    query=user_prompt,
                    language="en",
                    limit=3
                )
                
                print_success(f"Found {len(search_results)} matching book(s)")
                for i, book in enumerate(search_results, 1):
                    authors = ", ".join(book.get('authors', [])) or "Unknown Author"
                    print_data(f"  Book {i}", f"{book.get('title', 'Unknown')} by {authors} (ID: {book.get('id')})")
                
                if not search_results:
                    print_warning("No search results found")
                    raise Exception("No books found")
                
                # Try to fetch and clean the first suitable story
                story_found = False
                for book_idx, book in enumerate(search_results[:2], 1):
                    if story_found:
                        break
                    
                    book_id = book["id"]
                    book_title = book.get("title", "Unknown")
                    authors = ", ".join(book.get('authors', [])) or "Unknown Author"
                    
                    print_substep(f"Step 3.2: Fetching book '{book_title}' (ID: {book_id})...")
                    print_data("  Title", book_title)
                    print_data("  Author(s)", authors)
                    
                    try:
                        raw_text = await gutenberg.fetch_story_text(book_id)
                        print_success(f"Fetched raw text: {len(raw_text)} characters")
                        
                        print_substep("Step 3.3: Cleaning and extracting story...")
                        print_info("Using gutenberg-cleaner library to remove headers/footers...")
                        clean_story = await gutenberg.clean_and_extract_story(
                            raw_text, 
                            use_llm_fallback=True, 
                            user_prompt=user_prompt
                        )
                        print_success(f"Cleaned story: {len(clean_story)} characters")
                        
                        # Validate we got actual story content
                        if not clean_story or len(clean_story) < 100:
                            print_warning(f"Cleaned story is too short ({len(clean_story)} chars), trying next book...")
                            continue
                        
                        if "project gutenberg" in clean_story.lower()[:500] and len(clean_story) < 2000:
                            print_warning("Cleaned story appears to be only legal notice, trying next book...")
                            continue
                        
                        print_substep("Step 3.4: Story extraction complete!")
                        print_info("Returning exact story (no adaptation - preserving original text)")
                        story = clean_story
                        story_found = True
                        
                        # Limit length if too long
                        if len(story) > 50000:
                            story = story[:50000] + "..."
                            print_info(f"Story truncated to 50000 characters for display")
                        
                    except Exception as e:
                        print_warning(f"Failed to process book '{book_title}': {str(e)}")
                        if book_idx < len(search_results[:2]):
                            print_info("Trying next book...")
                        continue
                
                if not story_found:
                    raise Exception("All books failed to process")
                
                await gutenberg.close()
                print_success(f"Story generated from Gutenberg ({len(story)} characters)")
                
            except Exception as e:
                await gutenberg.close()
                raise e
            
        except Exception as e:
            print_error(f"Gutenberg generation failed: {str(e)}")
            print_warning("Falling back to AI generation...")
            story_source = "AI"
            story = await StoryService._generate_from_ai(messages, timeout=300)
            print_success(f"Story generated from AI ({len(story)} characters)")
    
    elif story_source == "HYBRID":
        print_substep("Generating hybrid story...")
        print_warning("HYBRID mode currently falls back to AI generation")
        story = await StoryService._generate_from_ai(messages, timeout=300)
        print_success(f"Story generated from AI ({len(story)} characters)")
    
    else:  # AI
        print_substep("Generating story from AI (Ollama)...")
        print_data("LLM Endpoint", f"{OLLAMA_BASE_URL}/api/chat")
        print_data("Model", OLLAMA_MODEL)
        
        story = await StoryService._generate_from_ai(messages, timeout=300)
        print_success(f"Story generated from AI ({len(story)} characters)")
    
    print_separator()
    
    # ============================================================================
    # STEP 4: Display Final Story
    # ============================================================================
    if story is None:
        print_error("Story generation failed - no story was created")
        return
    
    print_step(4, "STORY DELIVERY")
    print_success("Story ready!")
    print_data("Source", story_source)
    print_data("Length", f"{len(story)} characters")
    print_data("Word Count", f"~{len(story.split())} words")
    
    print_separator()
    print(f"\n{Colors.BOLD}{Colors.GREEN}{'─'*80}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.GREEN}📖 YOUR BEDTIME STORY 📖{Colors.END}")
    print(f"{Colors.BOLD}{Colors.GREEN}{'─'*80}{Colors.END}\n")
    print(f"{Colors.END}{story}{Colors.END}")
    print(f"\n{Colors.BOLD}{Colors.GREEN}{'─'*80}{Colors.END}\n")
    
    # ============================================================================
    # Summary
    # ============================================================================
    print_separator()
    print(f"\n{Colors.BOLD}{Colors.HEADER}JOURNEY SUMMARY{Colors.END}")
    print_data("User", f"{user.display_name} (age {user.age})")
    print_data("Prompt", user_prompt)
    print_data("Story Source", story_source)
    print_data("Story Length", f"{len(story)} characters")
    print_data("Completion Time", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    
    print(f"\n{Colors.BOLD}{Colors.GREEN}✨ Journey completed successfully! ✨{Colors.END}\n")


async def main():
    """Main entry point"""
    print(f"{Colors.BOLD}{Colors.HEADER}")
    print("╔══════════════════════════════════════════════════════════════════════════════╗")
    print("║                  🌙 BEDTIME STORY JOURNEY DEMONSTRATOR ✨                  ║")
    print("╚══════════════════════════════════════════════════════════════════════════════╝")
    print(f"{Colors.END}")
    
    # Get user prompt
    print(f"\n{Colors.CYAN}Please enter your bedtime story request:{Colors.END}")
    print(f"{Colors.CYAN}(Examples: 'Tell me a story about a brave princess',")
    print(f"           'I want to hear Alice in Wonderland',")
    print(f"           'Tell me a classic fairy tale'){Colors.END}\n")
    
    user_prompt = input(f"{Colors.BOLD}Your request: {Colors.END}").strip()
    
    if not user_prompt:
        print_error("No prompt provided. Exiting.")
        return
    
    try:
        await demo_story_journey(user_prompt)
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Journey interrupted by user.{Colors.END}")
    except Exception as e:
        print_error(f"Journey failed: {str(e)}")
        import traceback
        print(f"\n{Colors.RED}Traceback:{Colors.END}")
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
