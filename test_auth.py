"""
Test script for authentication endpoints
"""

import httpx
import json
import time


def test_signup():
    """Test user signup"""
    print("Testing user signup...")
    # Use a shorter unique username (max 20 chars)
    timestamp = str(int(time.time()))[-6:]  # Last 6 digits of timestamp
    unique_username = f"test_{timestamp}"  # Max 11 chars
    try:
        response = httpx.post(
            "http://localhost:8000/auth/signup",
            json={
                "username": unique_username,
                "display_name": "Princess Luna",
                "age": 8,
                "password": "mystory123",
                "favorite_themes": "adventure, magic, princesses"
            },
            timeout=10.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 201:
            result = response.json()
            print(f"✅ User created successfully!")
            print(f"   Username: {result.get('username')}")
            print(f"   Display Name: {result.get('display_name')}")
            print(f"   Age: {result.get('age')}")
            return unique_username, "mystory123"
        elif response.status_code == 400:
            # Check if it's because username already exists
            error_text = response.text.lower()
            if "already taken" in error_text or "username" in error_text:
                print(f"⚠️  Username already exists, trying with existing user 'storylover123'")
                # Try to use existing user for signin test
                return "storylover123", "mystory123"
            else:
                print(f"❌ Error: {response.text}")
                return None, None
        else:
            print(f"❌ Error: {response.text}")
            return None, None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None, None


def test_signin(username: str, password: str):
    """Test user signin"""
    print("\nTesting user signin...")
    try:
        response = httpx.post(
            "http://localhost:8000/auth/signin",
            data={
                "username": username,
                "password": password
            },
            timeout=10.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Sign in successful!")
            print(f"   Token: {result.get('access_token')[:50]}...")
            print(f"   Username: {result.get('username')}")
            print(f"   Display Name: {result.get('display_name')}")
            return result.get('access_token')
        else:
            print(f"❌ Error: {response.text}")
            return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


def test_signin_wrong_password():
    """Test signin with wrong password"""
    print("\nTesting signin with wrong password (should fail)...")
    try:
        response = httpx.post(
            "http://localhost:8000/auth/signin",
            data={
                "username": "storylover123",
                "password": "wrongpassword"
            },
            timeout=10.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 401:
            print(f"✅ Correctly rejected wrong password!")
            return True
        else:
            print(f"❌ Should have rejected wrong password")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_get_me(token: str):
    """Test getting current user info"""
    print("\nTesting get current user info...")
    try:
        response = httpx.get(
            "http://localhost:8000/auth/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 200:
            result = response.json()
            print(f"✅ User info retrieved!")
            print(f"   Username: {result.get('username')}")
            print(f"   Display Name: {result.get('display_name')}")
            print(f"   Age: {result.get('age')}")
            print(f"   Favorite Themes: {result.get('favorite_themes')}")
            return True
        else:
            print(f"❌ Error: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_duplicate_signup(username: str):
    """Test duplicate username signup"""
    print("\nTesting duplicate username (should fail)...")
    try:
        response = httpx.post(
            "http://localhost:8000/auth/signup",
            json={
                "username": username,  # Try to use existing username
                "display_name": "Another User",
                "age": 10,
                "password": "password123"
            },
            timeout=10.0
        )
        print(f"Status: {response.status_code}")
        if response.status_code == 400:
            print(f"✅ Correctly rejected duplicate username!")
            return True
        else:
            print(f"❌ Should have rejected duplicate username")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("Bedtime Story App - Authentication Tests")
    print("=" * 60)
    
    # Test signup (or get existing user)
    username, password = test_signup()
    if not username or not password:
        print("\n❌ Signup test failed. Make sure the server is running.")
        exit(1)
    
    # Test duplicate signup
    test_duplicate_signup(username)
    
    # Test signin with wrong password
    test_signin_wrong_password()
    
    # Test signin with correct credentials
    token = test_signin(username, password)
    if not token:
        print("\n❌ Signin test failed.")
        exit(1)
    
    # Test get current user
    test_get_me(token)
    
    print("\n" + "=" * 60)
    print("✅ All authentication tests completed!")
    print("=" * 60)

