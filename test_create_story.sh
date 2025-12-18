#!/bin/bash
# Test create_story API endpoint

# Replace with your JWT token
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ0ZXN0XzczMDM5NSIsImV4cCI6MTc2ODMyMjYwNn0.Rds0RjqyWAqPdIJsy8a7gMxG0LKG1WoAWnt2OjfO_-4"

# Create a story
curl -X POST http://localhost:8000/stories/create \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Tell me a bedtime story about a brave knight who saves a magical kingdom"
  }' | python -m json.tool


