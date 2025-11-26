# Application Architecture

## Current Architecture: Shared LLM with Stateless Requests

### How It Works Now

```
User 1 → FastAPI → Ollama (Mistral) → Response
User 2 → FastAPI → Ollama (Mistral) → Response
User 3 → FastAPI → Ollama (Mistral) → Response
```

**Characteristics:**
- ✅ All users share the same Ollama LLM instance
- ✅ Each request is independent (stateless)
- ✅ No conversation history stored
- ✅ No per-user personalization
- ✅ Simple and fast

**Limitations:**
- ❌ No conversation context (can't say "continue the story")
- ❌ No personalization based on user preferences
- ❌ No story history per user
- ❌ Each request starts fresh

---

## Option 1: Per-User Conversation History (Recommended)

### How It Would Work

```
User 1 → FastAPI → [Load User Context] → Ollama → [Save Conversation] → Response
User 2 → FastAPI → [Load User Context] → Ollama → [Save Conversation] → Response
```

**Features:**
- ✅ Each user has their own conversation history
- ✅ Stories can continue across requests
- ✅ Personalized based on user age and favorite themes
- ✅ Story history saved per user

**Implementation:**
- Add `Conversation` table to store chat history
- Load previous messages when user makes request
- Save new messages after each response
- Use user's age and themes for story personalization

---

## Option 2: Separate AI Agents Per User

### How It Would Work

```
User 1 → FastAPI → [Agent 1] → Ollama Instance 1 → Response
User 2 → FastAPI → [Agent 2] → Ollama Instance 2 → Response
```

**Features:**
- ✅ Complete isolation between users
- ✅ Each user has dedicated resources
- ✅ Maximum personalization

**Limitations:**
- ❌ Requires multiple Ollama instances (resource intensive)
- ❌ Complex to manage
- ❌ Not practical for most use cases

---

## Recommendation

**For a bedtime story app, Option 1 (Per-User Conversation History) is recommended because:**

1. **Efficient**: Single Ollama instance serves all users
2. **Personalized**: Stories can be customized per user
3. **Contextual**: Can continue conversations
4. **Scalable**: Can handle many users with one LLM
5. **Practical**: Matches real-world usage patterns

### What Would Be Added

1. **Conversation History Table**
   - Store messages per user
   - Link conversations to users
   - Track story sessions

2. **Personalized Prompts**
   - Include user's age in prompts
   - Use favorite themes
   - Reference previous stories

3. **Story Management**
   - Save/load story sessions
   - Continue ongoing stories
   - Story history per user

---

## Current vs. Enhanced Architecture

### Current (Stateless)
```python
# User makes request
POST /mcp/query {"query": "Tell me a story"}

# System responds (no context)
→ Ollama: "Once upon a time..."
```

### Enhanced (With History)
```python
# User makes request
POST /mcp/query {"query": "Continue the story"}

# System loads context
→ Load user's previous messages
→ Load user's age and themes
→ Build personalized prompt

# System responds with context
→ Ollama: [Previous context] + "And then the princess..."
```

---

## Next Steps

If you want per-user conversation history, I can implement:
1. Conversation history database table
2. Message storage and retrieval
3. Personalized story generation
4. Story continuation features
5. User-specific story sessions

Would you like me to implement this?

