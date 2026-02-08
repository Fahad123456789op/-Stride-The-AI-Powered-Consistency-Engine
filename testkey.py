import google.generativeai as genai

API_KEY = "AIzaSyBTdP1scUSpfJHW3PiJtaHV8r5QnuPiaB8"
genai.configure(api_key=API_KEY)

print("Available models:")
for m in genai.list_models():
    if 'generateContent' in m.supported_generation_methods:
        print(m.name)