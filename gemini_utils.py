import google.generativeai as genai

# 🔑 Directly set API Key here
GOOGLE_API_KEY = "AIzaSyC6PJg_2EJ7ngBt8D79k-CahGv6FSH3Ybs"
genai.configure(api_key=GOOGLE_API_KEY)

def get_gemini_response(input_text, pdf_text, prompt, model_name="gemini-1.5-flash"):
    model = genai.GenerativeModel(model_name)
    response = model.generate_content([input_text, pdf_text, prompt])
    return response.text
