# Gutenberg Story Flow and Endpoints

## Current Flow When `story_source = "GUTENBERG"`

### 1. Story Planning (LLM Reasoning)
- **Service**: `StoryPlanningService.decide_story_plan()`
- **Ollama Endpoint**: `POST http://localhost:9000/api/chat`
- **Purpose**: LLM decides if GUTENBERG should be used
- **No Gutenberg tools used here** (simplified in recent fix)

### 2. Story Generation (GUTENBERG Path)
- **Service**: `StoryService._generate_from_gutenberg()`
- **Flow**:

#### Step 1: Search Gutenberg
- **Method**: `GutenbergTool.search_stories()`
- **Endpoint**: `GET https://gutendex.com/books/?search={query}&languages=en`
- **API**: Gutendex API (wrapper for Project Gutenberg)
- **Returns**: List of book metadata (id, title, authors, etc.)

#### Step 2: Fetch Story Text
- **Method**: `GutenbergTool.fetch_story_text(book_id)`
- **Step 2a - Get Metadata**:
  - **Endpoint**: `GET https://gutendex.com/books/{book_id}/`
  - **Purpose**: Get download URLs for different formats
- **Step 2b - Fetch Text**:
  - **Endpoint**: `GET {download_url}` (from Gutenberg mirrors)
  - **Mirrors Used**:
    - `https://www.gutenberg.org`
    - `https://gutenberg.pglaf.org`
  - **Format**: `txt.utf-8` (preferred) or `text/plain`
  - **Returns**: Raw text content

#### Step 3: Clean Story
- **Method**: `GutenbergTool.clean_and_extract_story(raw_text)`
- **Purpose**: Remove Gutenberg headers, footers, metadata
- **Returns**: Cleaned story text

#### Step 4: Return Exact Story ✅
- **Action**: Return the cleaned story exactly as-is
- **Purpose**: Preserve the original classic stories without modification
- **Note**: No adaptation is performed - stories are returned in their original form

### 3. Return Exact Story
- The exact story from Gutenberg is returned, preserving the original text

## Current Implementation

**When GUTENBERG is selected, the story is returned EXACTLY as it was written.**

The flow is:
1. ✅ Search Gutenberg → Find book
2. ✅ Fetch exact story text → Get original
3. ✅ Clean story → Remove headers/footers/metadata only
4. ✅ **Return exact story** → Original text preserved (no rewriting)

## Endpoints Summary

| Step | Service | Endpoint | Purpose |
|------|---------|----------|---------|
| Planning | Ollama | `POST http://localhost:9000/api/chat` | Decide story source |
| Search | Gutendex | `GET https://gutendex.com/books/?search=...` | Search for books |
| Metadata | Gutendex | `GET https://gutendex.com/books/{id}/` | Get download URLs |
| Fetch | Gutenberg | `GET {download_url}` | Get raw text |
| Return | - | - | **Return exact story** ✅ |

## Implementation Details

### Story Selection from Collections
When a Gutenberg book contains multiple stories (like "Hans Andersen's Fairy Tales"):
- The LLM analyzes the user's prompt
- Identifies all available stories in the collection
- Selects the story that best matches the user's request
- Extracts only that selected story
- Returns it exactly as written (no adaptation)

### Text Cleaning Process
The cleaning process removes:
- Legal notices and copyright information
- Project Gutenberg headers and footers
- START/END markers
- Website URLs and references
- Metadata (Title, Author, Release Date, etc.)

**Important**: Only structural elements are removed. The actual story content remains unchanged.

## Logging

Detailed logging tracks:
- User prompt extraction
- Gutenberg search queries and results
- Book fetching (ID, title, text length)
- Story cleaning and extraction
- Story selection from collections (if applicable)
- Exact story return (no adaptation)

Check server logs for `[GUTENBERG]` prefix to see the flow.

## Example Flow

**User Request**: "Tell me the story of Alice in Wonderland"

1. LLM decides: `story_source = "GUTENBERG"`
2. Search Gutenberg: Finds "Alice's Adventures in Wonderland" (ID: 11)
3. Fetch text: Gets raw text from Gutenberg
4. Clean text: Removes headers/footers, keeps story content
5. Return: Exact story as written by Lewis Carroll

**Result**: User receives the original, unmodified classic story.

