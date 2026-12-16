
import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

# Load backend .env file
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path)

# Read API key without displaying it
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: Gemini API key not found in .env")
    raise SystemExit(1)

try:
    # Connect to Gemini
    client = genai.Client(api_key=api_key)

    # Send a small test prompt
    response = client.models.generate_content(
        model="gemini-3.8-flash",
        contents="Reply with: Gemini connection successful!"
    )

    print("SUCCESS: Gemini API connected!")
    print("Gemini response:")
    print(response.text)

except Exception as error:
    print("Gemini connection failed.")
    print("Error:", str(error))
