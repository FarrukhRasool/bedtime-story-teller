# Troubleshooting Guide: Story Creation Timeout Issues

## Problem

When running `test_create_story.sh`, the request was timing out after 2+ minutes with the error:
```json
{
    "detail": "Story service temporarily unavailable. Please ensure Ollama is running."
}
```

## Root Cause

1. **Ollama is running correctly** on port 9000 ✅
2. **Ollama is very slow** - Taking 20-25 seconds for simple responses
3. **Timeout too short** - The default timeout of 120 seconds is insufficient for full story generation
4. **Ollama chat endpoint works** - Direct testing shows Ollama responds, but slowly

## Solution Applied

### 1. Increased Timeouts

**Files Updated:**
- `services/story_service.py`:
  - `_generate_from_ai()`: timeout increased from 120s → 300s (5 minutes)
  - `_generate_from_gutenberg()`: timeout increased from 120s → 300s
  - `generate_story()`: default timeout increased from 120s → 300s

- `routers/stories.py`:
  - Story generation timeout increased from 120s → 300s

- `test_create_story.sh`:
  - curl timeout increased from default → 360s (6 minutes)
  - Added informative message about expected wait time

### 2. Verification

To verify Ollama is working:
```bash
# Test Ollama directly
curl -X POST http://localhost:9000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"model": "mistral:latest", "messages": [{"role": "user", "content": "Say hello"}], "stream": false}'
```

To test story creation:
```bash
./test_create_story.sh
```

## Expected Behavior

- **Short prompts**: 30-60 seconds
- **Normal story prompts**: 2-5 minutes
- **Complex/long stories**: Up to 5 minutes

## If Issues Persist

1. **Check Ollama is running:**
   ```bash
   curl http://localhost:9000/api/tags
   ```

2. **Check FastAPI server:**
   ```bash
   curl http://localhost:8000/health
   ```

3. **Run troubleshooting script:**
   ```bash
   ./troubleshoot_ollama.sh
   ```

4. **Check server logs** for detailed error messages

## Performance Notes

- Ollama on port 9000 is working but slow
- Consider using a faster model or optimizing Ollama configuration
- For production, consider:
  - Using a faster LLM model
  - Implementing streaming responses
  - Adding progress indicators for long requests

