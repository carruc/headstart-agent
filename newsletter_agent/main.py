import sys
import os

# Add the current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from newsletters.registry import init_db, register
from auth.gmail_auth import get_credentials

if __name__ == "__main__":
    init_db()
    try:
        creds = get_credentials()  # triggers browser login once
        if creds and creds.valid:
            print("✅ Auth successful. Run: streamlit run ui/app.py")
        else:
            print("❌ Auth failed to obtain valid credentials.")
    except Exception as e:
        print(f"❌ Error during authentication: {e}")
        print("Make sure you have downloaded credentials.json from Google Cloud Console and placed it in this directory.")
