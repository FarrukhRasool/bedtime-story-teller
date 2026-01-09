# User Journey: Story Creation Flow

## Scenario: 8-year-old "Princess Luna" requests a classic fairy tale

### User Profile
- **Username**: princessluna
- **Display Name**: Princess Luna
- **Age**: 8
- **Favorite Themes**: adventure, magic, princesses

---

## Step-by-Step Journey

### 1. User Makes Request
```
POST /stories/create
Headers:
  Authorization: Bearer <JWT_TOKEN>
Body:
{
  "prompt": "Tell me a classic fairy tale"
}
```

### 2. Authentication & Authorization
```
✅ JWT Token validated
✅ User authenticated: princessluna
✅ Current user loaded:
   - id: 1
   - age: 8
   - display_name: "Princess Luna"
   - favorite_themes: "adventure, magic, princesses"
```

### 3. Story Intent Orchestration
```
StoryService.create_story_intent()
  ↓
Input:
  - user.age = 8
  - user.display_name = "Princess Luna"
  - user.favorite_themes = ["adventure", "magic", "princesses"]
  - raw_prompt = "Tell me a classic fairy tale"
  ↓
Process:
  - Detects keyword "classic" → requires_famous_story = True
  - Parses themes: ["adventure", "magic", "princesses"]
  - Sets personalization = {"enabled": True}
  ↓
Output: StoryIntent
{
  user_age: 8,
  user_display_name: "Princess Luna",
  favorite_themes: ["adventure", "magic", "princesses"],
  raw_prompt: "Tell me a classic fairy tale",
  requires_famous_story: True,  ← Detected from "classic"
  personalization: {"enabled": True}
}
```

### 4. LLM Reasoning & Decision Policy
```
StoryPlanningService.decide_story_plan(user, user_request, story_intent)
  ↓
LLM Reasoning Step:
  - Loads prompt template from prompts/decide_story_plan.txt
  - Sends user context and request to Ollama LLM
  - LLM analyzes and returns JSON decision
  ↓
LLM Response (if successful):
{
  "desired_source": "GUTENBERG",
  "use_gutenberg_tool": true,
  "reason": "User requested a classic fairy tale"
}
  ↓
Fallback (if LLM fails):
  decide_story_source(intent_dict) from decision_policy.py
  Decision Logic:
    1. requiresFamousStory = True? ✅ YES
       → Return "GUTENBERG"
  ↓
Result: "GUTENBERG"
```

### 5. Conversation Management
```
ConversationService.get_or_create_conversation()
  ↓
Check: conversation_id = None (new conversation)
  ↓
Action: Create new conversation
  - user_id: 1
  - story_source: "GUTENBERG"  ← From decision policy
  - title: None (will be auto-generated)
  ↓
Result: Conversation(id=123, story_source="GUTENBERG")
```

### 6. Intent to Prompt Conversion
```
StoryService.intent_to_prompt(story_intent)
  ↓
StoryIntent.to_prompt()
  ↓
Generated Prompt:
"You are a magical bedtime story teller for a 8-year-old child named Princess Luna.
Create an engaging, age-appropriate bedtime story. Include themes like: adventure, magic, princesses.
Make it warm, comforting, and suitable for bedtime.

User's request: Tell me a classic fairy tale

Tell the story:"
```

### 7. Conversation Context Loading
```
ConversationService.get_conversation_messages(conversation_id=123)
  ↓
Database Query: SELECT * FROM messages WHERE conversation_id = 123
  ↓
Result: []  (Empty - new conversation)
  ↓
Messages Array:
[
  {"role": "user", "content": "You are a magical bedtime story teller..."}
]
```

### 8. Story Generation (GUTENBERG Path)
```
StoryService.generate_story(messages, story_source="GUTENBERG")
  ↓
_generate_from_gutenberg(messages)
  ↓
Step 8a: Extract User Prompt
  - From messages: "Tell me a classic fairy tale"
  ↓
Step 8b: Search Gutenberg
  gutenberg.search_stories("Tell me a classic fairy tale", language="en", limit=3)
  ↓
  API Call: GET https://gutendex.com/books/?search=Tell%20me%20a%20classic%20fairy%20tale&languages=en
  ↓
  Results:
  [
    {
      "id": 2591,
      "title": "Grimms' Fairy Tales",
      "authors": ["Grimm, Jacob", "Grimm, Wilhelm"]
    },
    ...
  ]
  ↓
Step 8c: Fetch Story Text
  gutenberg.fetch_story_text(book_id=2591)
  ↓
  API Call: GET https://www.gutenberg.org/files/2591/2591-0.txt
  ↓
  Raw Text: "*** START OF PROJECT GUTENBERG EBOOK...\n\nOnce upon a time...\n\n...*** END OF PROJECT GUTENBERG EBOOK ***"
  ↓
Step 8d: Clean and Extract
  gutenberg.clean_and_extract_story(raw_text, user_prompt=user_prompt)
  ↓
  Process:
    - Uses gutenberg-cleaner library (super_cleaner) for robust cleaning
    - Removes: "*** START OF PROJECT GUTENBERG EBOOK ***", metadata, legal notices
    - Detects if collection (multiple stories)
    - If collection: LLM selects best matching story based on user_prompt
    - If single story: Extracts story content directly
    - Post-processing: Removes [deleted] markers, normalizes whitespace
  ↓
  Cleaned Story: "Once upon a time, in a faraway kingdom..."
  Note: Story is returned exactly as written (no adaptation)
  ↓
Step 8e: Limit Length
  - If > 5000 chars: truncate to 5000 + "..."
  ↓
Final Story Content: "Once upon a time, in a faraway kingdom, there lived a beautiful princess..."
```

### 9. Save to Database
```
Save User Message:
  ConversationService.save_message(conversation_id=123, role="user", content="Tell me a classic fairy tale")
  ↓
Save Assistant Response:
  ConversationService.save_message(conversation_id=123, role="assistant", content="Once upon a time...")
  ↓
Update Conversation:
  - updated_at: current timestamp
  - title: "Once upon a time, in a faraway kingdom..." (auto-generated from first 50 chars)
```

### 10. Response to User
```
HTTP 200 OK
{
  "status": "success",
  "conversation_id": 123,
  "title": "Once upon a time, in a faraway kingdom...",
  "story": "Once upon a time, in a faraway kingdom, there lived a beautiful princess...",
  "story_source": "GUTENBERG",              ← Source actually used
  "intent_decision_source": "GUTENBERG",    ← Decision from intent
  "model": "mistral:latest"
}
```

---

## Alternative Journey: Continuing Conversation

### User Continues Story
```
POST /stories/create
{
  "prompt": "What happens next?",
  "conversation_id": 123  ← Existing conversation
}
```

### Key Differences:
1. **LLM Reasoning**: Still runs but result is only used for response metadata
2. **Conversation**: Loads existing conversation (story_source="GUTENBERG")
3. **Context**: Loads previous messages:
   ```
   [
     {"role": "user", "content": "Tell me a classic fairy tale"},
     {"role": "assistant", "content": "Once upon a time..."}
   ]
   ```
4. **Generation**: Uses existing story_source ("GUTENBERG") for consistency
5. **Response**: 
   ```json
   {
     "story_source": "GUTENBERG",              ← From conversation
     "intent_decision_source": "GUTENBERG",    ← From current intent
     ...
   }
   ```

---

## Journey Variations

### Journey A: Personalized AI Story
**User**: "Tell me a story about a brave knight"
**Decision**: AI (personalization enabled)
**Flow**: StoryService.generate_story() → _generate_from_ai() → Ollama LLM
**Result**: AI-generated personalized story

### Journey B: Hybrid Story
**User**: "Tell me an educational bedtime story" (has themes + story_type)
**Decision**: HYBRID (from LLM reasoning or decision policy)
**Flow**: HYBRID currently falls back to AI generation (see story_service.py line 79)
**Result**: AI-generated story (HYBRID implementation pending)

### Journey C: Classic Story (GUTENBERG)
**User**: "Tell me a classic fairy tale"
**Decision**: GUTENBERG (requiresFamousStory=True)
**Flow**: Gutenberg search → fetch → clean → return
**Result**: Classic story from Project Gutenberg

---

## Data Flow Diagram

```
User Request
    │
    ├─→ Authentication (JWT)
    │
    ├─→ Story Intent Creation
    │   └─→ Parse user data (age, themes, prompt)
    │
    ├─→ LLM Reasoning (Primary)
    │   └─→ StoryPlanningService.decide_story_plan()
    │       ├─→ LLM analyzes request → Returns decision
    │       └─→ Fallback: decide_story_source(intent)
    │           ├─→ requiresFamousStory? → GUTENBERG
    │           ├─→ personalization? → AI
    │           ├─→ themes + story_type? → HYBRID
    │           └─→ Default → AI
    │
    ├─→ Conversation Management
    │   ├─→ New: Create with story_source
    │   └─→ Continue: Load existing (preserve story_source)
    │
    ├─→ Intent → Prompt Conversion
    │   └─→ Add age, themes, personalization
    │
    ├─→ Load Conversation History
    │   └─→ Previous messages for context
    │
    └─→ Story Generation
        ├─→ GUTENBERG Path:
        │   ├─→ search_stories()
        │   ├─→ fetch_story_text()
        │   └─→ clean_and_extract_story()
        │
        └─→ AI Path:
            └─→ Ollama LLM (with full context)
                │
                └─→ Response
```

---

## Key Decision Points

1. **New vs. Continuing**: `conversation_id` determines if new or existing
2. **Source Decision**: Always calculated from intent, but only used for new conversations
3. **Context Preservation**: Continuing conversations maintain their original source
4. **Fallback Strategy**: Gutenberg failures → AI, AI failures → Error

---

## Example Responses

### New Conversation (GUTENBERG)
```json
{
  "status": "success",
  "conversation_id": 123,
  "title": "Grimms' Fairy Tales",
  "story": "Once upon a time...",
  "story_source": "GUTENBERG",
  "intent_decision_source": "GUTENBERG",
  "model": "mistral:latest"
}
```

### New Conversation (AI)
```json
{
  "status": "success",
  "conversation_id": 124,
  "title": "The Brave Knight's Adventure",
  "story": "Once upon a time, there was a brave knight...",
  "story_source": "AI",
  "intent_decision_source": "AI",
  "model": "mistral:latest"
}
```

### Continuing Conversation
```json
{
  "status": "success",
  "conversation_id": 123,
  "title": "Grimms' Fairy Tales",
  "story": "And then the princess...",
  "story_source": "GUTENBERG",        ← From conversation
  "intent_decision_source": "AI",     ← From current intent (but not used)
  "model": "mistral:latest"
}
```

---

**Note**: Make sure Ollama is running on port 9000 (or configure it in `config.py`) before starting the application. The app requires a local Ollama instance with the Mistral model installed.

