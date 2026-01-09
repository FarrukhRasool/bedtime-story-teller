#!/bin/bash
# Test create_story API endpoint

# Replace with your JWT token
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0XzczMDM5NSIsImV4cCI6MTc2ODMyMjYwNn0.Rds0RjqyWAqPdIJsy8a7gMxG0LKG1WoAWnt2OjfO_-4"

# Create a story (with 360 second timeout - Ollama can be slow)
echo "Creating story (this may take 2-5 minutes, Ollama is processing)..."
echo ""

# Capture response (use -s to suppress curl progress output)
RESPONSE=$(curl -s --max-time 360 -X POST http://localhost:8000/stories/create \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Tell me a bedtime story about a brave knight"
  }')

# Extract and print specific fields
echo "=========================================="
echo "Key Fields:"
echo "=========================================="
echo ""

STORY=$(echo "$RESPONSE" | python -c "import sys, json; data = json.load(sys.stdin); print(data.get('story', 'N/A'))" 2>/dev/null)
STORY_SOURCE=$(echo "$RESPONSE" | python -c "import sys, json; data = json.load(sys.stdin); print(data.get('story_source', 'N/A'))" 2>/dev/null)
STATUS=$(echo "$RESPONSE" | python -c "import sys, json; data = json.load(sys.stdin); print(data.get('status', 'N/A'))" 2>/dev/null)
CONV_ID=$(echo "$RESPONSE" | python -c "import sys, json; data = json.load(sys.stdin); print(data.get('conversation_id', 'N/A'))" 2>/dev/null)
TITLE=$(echo "$RESPONSE" | python -c "import sys, json; data = json.load(sys.stdin); print(data.get('title', 'N/A'))" 2>/dev/null)

echo "status: $STATUS"
echo "conversation_id: $CONV_ID"
echo "title: $TITLE"
echo "story_source: $STORY_SOURCE"
echo ""
echo "story:"
echo "$STORY"
echo ""

# Also print full formatted JSON
#echo "=========================================="
#echo "Full Formatted JSON Response:"
#echo "=========================================="
#echo ""
#echo "$RESPONSE" | python -m json.tool 2>/dev/null || echo "Error parsing JSON. Raw response: $RESPONSE"


