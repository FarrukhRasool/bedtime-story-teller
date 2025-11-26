#!/usr/bin/env python3
"""
Diagnostic script to check application structure
"""

import sys

def test_imports():
    """Test all imports"""
    print("=" * 60)
    print("Testing Imports")
    print("=" * 60)
    
    tests = [
        ("database", "from database import Base, engine, User, Conversation, Message"),
        ("config", "from config import OLLAMA_BASE_URL, OLLAMA_MODEL"),
        ("auth", "from auth import get_current_user, get_password_hash"),
        ("models", "from models import UserSignup, StoryRequest, ConversationResponse"),
        ("services", "from services import StoryService, ConversationService, LLMService"),
        ("routers.auth", "from routers import auth"),
        ("routers.stories", "from routers import stories"),
        ("routers.llm", "from routers import llm"),
        ("app", "from app import app"),
    ]
    
    failed = []
    for name, import_stmt in tests:
        try:
            exec(import_stmt)
            print(f"✅ {name}")
        except Exception as e:
            print(f"❌ {name}: {e}")
            failed.append((name, str(e)))
    
    return failed


def test_app_creation():
    """Test app creation"""
    print("\n" + "=" * 60)
    print("Testing App Creation")
    print("=" * 60)
    
    try:
        from app import app
        print(f"✅ App created successfully")
        print(f"✅ Title: {app.title}")
        print(f"✅ Routes registered: {len(app.routes)}")
        
        # List all route paths
        route_paths = [r.path for r in app.routes if hasattr(r, 'path')]
        print(f"\nRegistered endpoints:")
        for path in sorted(set(route_paths))[:10]:
            print(f"  - {path}")
        if len(route_paths) > 10:
            print(f"  ... and {len(route_paths) - 10} more")
        
        return True
    except Exception as e:
        print(f"❌ App creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_routers():
    """Test router structure"""
    print("\n" + "=" * 60)
    print("Testing Routers")
    print("=" * 60)
    
    try:
        from routers import auth, stories, llm
        
        print(f"✅ auth router: {len(auth.router.routes)} routes")
        print(f"✅ stories router: {len(stories.router.routes)} routes")
        print(f"✅ conversation router: {len(stories.conversation_router.routes)} routes")
        print(f"✅ llm router: {len(llm.router.routes)} routes")
        print(f"✅ mcp router: {len(llm.mcp_router.routes)} routes")
        
        return True
    except Exception as e:
        print(f"❌ Router test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all diagnostic tests"""
    print("\n🔍 Application Diagnostic Check\n")
    
    failed_imports = test_imports()
    app_ok = test_app_creation()
    routers_ok = test_routers()
    
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    
    if failed_imports:
        print(f"❌ {len(failed_imports)} import(s) failed:")
        for name, error in failed_imports:
            print(f"   - {name}: {error}")
        return 1
    
    if not app_ok:
        print("❌ App creation failed")
        return 1
    
    if not routers_ok:
        print("❌ Router test failed")
        return 1
    
    print("✅ All checks passed!")
    print("\nThe application structure is correct.")
    print("If you're seeing errors, please share:")
    print("  1. The exact error message")
    print("  2. When it occurs (startup, specific endpoint, etc.)")
    print("  3. The command you ran")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())

