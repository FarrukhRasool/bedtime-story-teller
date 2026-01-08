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

#### Step 4: Adapt Story with LLM ⚠️ **THIS IS THE ISSUE**
- **Method**: `StoryService.adapt_story_with_llm()`
- **Ollama Endpoint**: `POST http://localhost:9000/api/chat`
- **Purpose**: Rewrite the story for bedtime
- **Problem**: This ADAPTS/REWRITES the story instead of returning the exact story

### 3. Return Adapted Story
- The adapted (rewritten) story is returned, not the original

## The Problem

**When GUTENBERG is selected, the story is being ADAPTED by the LLM instead of returned as-is.**

The flow is:
1. ✅ Search Gutenberg → Find book
2. ✅ Fetch exact story text → Get original
3. ✅ Clean story → Remove headers/footers
4. ❌ **Adapt with LLM → REWRITES the story** (This changes the original!)

## Endpoints Summary

| Step | Service | Endpoint | Purpose |
|------|---------|----------|---------|
| Planning | Ollama | `POST http://localhost:9000/api/chat` | Decide story source |
| Search | Gutendex | `GET https://gutendex.com/books/?search=...` | Search for books |
| Metadata | Gutendex | `GET https://gutendex.com/books/{id}/` | Get download URLs |
| Fetch | Gutenberg | `GET {download_url}` | Get raw text |
| Adapt | Ollama | `POST http://localhost:9000/api/chat` | **Rewrite story** ⚠️ |

## Solution Options

### Option 1: Return Exact Story (No Adaptation)
Remove the adaptation step for GUTENBERG stories:

```python
# In _generate_from_gutenberg(), replace:
adapted_story = await StoryService.adapt_story_with_llm(...)
return adapted_story

# With:
return clean_story  # Return exact story
```

### Option 2: Make Adaptation Optional
Add a flag to control whether to adapt:

```python
# Return exact story if user wants it
if return_exact:
    return clean_story
else:
    return await StoryService.adapt_story_with_llm(...)
```

### Option 3: Only Adapt for Age Appropriateness
Keep adaptation but make it minimal (only for language simplification, not full rewrite).

## Logging Added

I've added detailed logging to track:
- User prompt extraction
- Gutenberg search queries and results
- Book fetching (ID, title, text length)
- Story cleaning
- Adaptation process

Check server logs for `[GUTENBERG]` prefix to see the flow.

