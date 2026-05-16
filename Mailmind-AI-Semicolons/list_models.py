import os
from dotenv import load_dotenv
load_dotenv()

api_key = os.getenv('GEMINI_API_KEY')
print(f"API Key available: {bool(api_key)}")

if api_key:
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        models = genai.list_models()
        print("\nAvailable models that support generateContent:")
        for model in models:
            if 'generateContent' in model.supported_generation_methods:
                print(f"  {model.name}")
    except Exception as e:
        print(f"Error listing models: {e}")
else:
    print("GEMINI_API_KEY not found")
