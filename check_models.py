import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("GOOGLE_API_KEY")
if not api_key:
    print("No API key found")
else:
    client = genai.Client(api_key=api_key)
    try:
        # Pager object
        pager = client.models.list()
        print("Available models:")
        for model in pager:
            print(f"- {model.name}")
            # The structure of model object might differ in new SDK, let's just print name first
    except Exception as e:
        print(f"Error listing models: {e}")
