import streamlit as st
from PyPDF2 import PdfReader
import google.generativeai as genai
import base64
import io
from PIL import Image
import docx

# Configure Gemini
GOOGLE_API_KEY = "AIzaSyC6PJg_2EJ7ngBt8D79k-CahGv6FSH3Ybs"
genai.configure(api_key=GOOGLE_API_KEY)

# Store all the prompts
input_prompt1 = """
You are an experienced Technical Human Resource Manager, your task is to review the provided resume against the job description.
Please share your professional evaluation on whether the candidate's profile aligns with the role.
Highlight the strengths and weaknesses of the applicant in relation to the specified job requirements.
"""

input_prompt2 = """
You are an advanced Career Advisor AI. Based on the resume and job description, suggest the top 5 ways the candidate
can improve their skills, knowledge, or certifications to better match the role.
Keep suggestions actionable and specific.
"""

input_prompt3 = """
You are an ATS (Applicant Tracking System) evaluator.
Evaluate the resume against the provided job description and give:
1. The ATS Match Percentage (%)
2. List of missing keywords/skills
3. Final thoughts
"""

input_prompt4 = """
You are an AI-powered ATS scoring system. Analyze the resume against the provided job description and job role.
Give the following:
1. Overall ATS Score (%)
2. Strengths of the candidate
3. Missing keywords/skills
4. Suggestions for improving the ATS score
Make the suggestions practical (e.g., add specific skills, certifications, or project experiences).
"""

input_prompt5 = """
You are a career guidance AI. Based on the resume and job description, suggest suitable companies for the candidate to apply to.
List 5 relevant companies with a brief reason for each suggestion.
"""

input_prompt6 = """
You are an advanced technical interview preparation AI.
Suggest interview questions and areas to focus on for the given job role, tailored to the companies you've recommended.
Make recommendations specific to each company and job role.
"""

input_prompt7 = """
Suggest top online resources and links for preparing for the recommended companies and the job role.
List at least 5 actionable websites, platforms, or articles for interview and skill preparation.
"""

chat_prompt = """
You are a helpful assistant. Use the conversation context and any uploaded files to answer the final question.

Context:
{context}

Uploaded Files:
{files}

Question:
{question}
"""

# PDF utility function
def input_pdf_setup(uploaded_file):
    if uploaded_file is not None:
        pdf_reader = PdfReader(uploaded_file)
        text_content = ""
        for page in pdf_reader.pages:
            if page.extract_text():
                text_content += page.extract_text() + "\n"
        return text_content
    else:
        raise FileNotFoundError("No file uploaded")

# Gemini response function
def get_gemini_response(input_text, pdf_text, prompt, model_name="gemini-1.5-flash"):
    model = genai.GenerativeModel(model_name)
    response = model.generate_content([input_text, pdf_text, prompt])
    return response.text

# File processing function
def process_uploaded_files(uploaded_files):
    file_content = ""
    if uploaded_files:
        for uploaded_file in uploaded_files:
            file_type = uploaded_file.type
            file_name = uploaded_file.name
            
            try:
                # Reset file pointer to beginning
                uploaded_file.seek(0)
                
                if file_type.startswith('image/'):
                    # Process image file
                    image = Image.open(uploaded_file)
                    buffered = io.BytesIO()
                    image_format = image.format if image.format else "PNG"
                    image.save(buffered, format=image_format)
                    img_str = base64.b64encode(buffered.getvalue()).decode()
                    file_content += f"\n[Uploaded Image: {file_name} (base64 encoded)]"
                
                elif file_type == 'application/pdf':
                    # Process PDF file
                    pdf_reader = PdfReader(uploaded_file)
                    pdf_text = ""
                    for page in pdf_reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            pdf_text += page_text + "\n"
                    file_content += f"\n[PDF Content from {file_name}]:\n{pdf_text}"
                
                elif file_type == 'text/plain':
                    # Process text file
                    text_content = uploaded_file.read().decode("utf-8")
                    file_content += f"\n[Text Content from {file_name}]:\n{text_content}"
                
                elif file_type == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document':
                    # Process Word document
                    doc = docx.Document(io.BytesIO(uploaded_file.read()))
                    doc_text = "\n".join([paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()])
                    file_content += f"\n[Word Document Content from {file_name}]:\n{doc_text}"
                
                else:
                    file_content += f"\n[Unsupported file type: {file_name} ({file_type})]"
                    
            except Exception as e:
                file_content += f"\n[Error processing {file_name}: {str(e)}]"
    
    return file_content

# Normal chatbot function (without file processing)
def simple_chat_with_ai(user_message, history=[]):
    try:
        # Use a model that supports generateContent
        model = genai.GenerativeModel('gemini-1.5-flash')
        
        # Convert history to the format expected by Gemini
        gemini_history = []
        for msg in history:
            if msg["role"] == "user":
                gemini_history.append({"role": "user", "parts": [msg["content"]]})
            else:
                gemini_history.append({"role": "model", "parts": [msg["content"]]})
        
        # Start chat session
        chat = model.start_chat(history=gemini_history)
        
        # Get response
        response = chat.send_message(user_message)
        
        # Update history
        updated_history = history + [
            {"role": "user", "content": user_message},
            {"role": "assistant", "content": response.text}
        ]
        
        return response.text, updated_history
        
    except Exception as e:
        error_msg = f"Error: {str(e)}"
        return error_msg, history

# Advanced chat function with file processing
def chat_with_ai(prompt, history, uploaded_files=None):
    # Build context from history
    context_parts = []
    for msg in history:
        role = msg.get("role", "user")
        content = msg.get("content", "")
        context_parts.append(f"{role.capitalize()}: {content}")
    context = "\n".join(context_parts)

    # Process uploaded files if any
    file_content = process_uploaded_files(uploaded_files) if uploaded_files else ""

    # Use prompt template
    template = chat_prompt

    try:
        filled_prompt = template.format(context=context, files=file_content, question=prompt)
    except Exception:
        filled_prompt = f"{template}\n\nContext:\n{context}\n\nUploaded Files:\n{file_content}\n\nQuestion:\n{prompt}"

    # Call Gemini wrapper
    response_text = get_gemini_response(filled_prompt, file_content, prompt)

    # Update history and return
    updated_history = history + [
        {"role": "user", "content": prompt},
        {"role": "assistant", "content": response_text}
    ]
    return response_text, updated_history

# Streamlit app
st.set_page_config(page_title="ATS + Career Guidance & AI Chat", layout="wide")
st.title("🤖 AI-Powered ATS & Career Chat Tool")

st.success("✅ Gemini API Key configured automatically")

st.sidebar.header("Resume & ATS")
uploaded_file = st.sidebar.file_uploader("Upload your Resume (PDF)", type=["pdf"])
job_role = st.sidebar.text_input("Job Role")
job_description = st.sidebar.text_area("Job Description")
option = st.sidebar.selectbox("Choose Option", [
    "1. Tell Me About the Resume",
    "2. How Can I Improve Skills",
    "3. ATS Match Percentage",
    "4. ATS Score & Improvements",
    "5. Suggested Companies",
    "6. Interview Prep Questions",
    "7. Prep Resources",
    "8. Simple AI Chat",
    "9. Advanced AI Chat with File Upload"
])

# -----------------------------
# Options 1–7 (ATS + Gemini)
# -----------------------------
if option in ["1. Tell Me About the Resume", "2. How Can I Improve Skills", 
              "3. ATS Match Percentage", "4. ATS Score & Improvements",
              "5. Suggested Companies", "6. Interview Prep Questions", 
              "7. Prep Resources"]:
    if st.sidebar.button("Generate"):
        if not (uploaded_file and job_description):
            st.warning("Please upload a resume and enter a job description.")
        else:
            pdf_text = input_pdf_setup(uploaded_file)
            prompt_text = job_description

            if option.startswith("1"):
                response = get_gemini_response(input_prompt1, pdf_text, prompt_text)
            elif option.startswith("2"):
                response = get_gemini_response(input_prompt2, pdf_text, prompt_text)
            elif option.startswith("3"):
                response = get_gemini_response(input_prompt3, pdf_text, prompt_text)
            elif option.startswith("4"):
                role_prompt = input_prompt4 + f"\nThe target job role is: {job_role}"
                response = get_gemini_response(role_prompt, pdf_text, prompt_text)
            elif option.startswith("5"):
                response = get_gemini_response(input_prompt5, pdf_text, prompt_text)
            elif option.startswith("6"):
                response = get_gemini_response(input_prompt6, pdf_text, prompt_text)
            elif option.startswith("7"):
                response = get_gemini_response(input_prompt7, pdf_text, prompt_text)

            st.subheader("Response:")
            st.write(response)

# -----------------------------
# Option 8 (Simple AI Chat)
# -----------------------------
elif option == "8. Simple AI Chat":
    st.subheader("💬 Simple AI Chat Assistant")
    
    # Initialize chat history
    if "simple_messages" not in st.session_state:
        st.session_state.simple_messages = []
        st.session_state.simple_messages.append({
            "role": "assistant", 
            "content": "Hello! I'm your AI assistant. How can I help you today?"
        })

    # Display chat messages
    for message in st.session_state.simple_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # React to user input
    if prompt := st.chat_input("What would you like to know?", key="simple_chat_input"):
        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Add user message to chat history
        st.session_state.simple_messages.append({"role": "user", "content": prompt})
        
        # Get response from AI
        with st.spinner("Thinking..."):
            try:
                response, updated_history = simple_chat_with_ai(prompt, st.session_state.simple_messages)
                
                # Display assistant response
                with st.chat_message("assistant"):
                    st.markdown(response)
                
                # Update chat history
                st.session_state.simple_messages = updated_history
                
            except Exception as e:
                error_msg = f"Sorry, I encountered an error: {str(e)}"
                with st.chat_message("assistant"):
                    st.error(error_msg)
                st.session_state.simple_messages.append({"role": "assistant", "content": error_msg})

# -----------------------------
# Option 9 (Advanced AI Chat with File Upload)
# -----------------------------
elif option == "9. Advanced AI Chat with File Upload":
    st.subheader("💬 Advanced AI Chat with File Upload")
    
    # Initialize chat history
    if "advanced_messages" not in st.session_state:
        st.session_state.advanced_messages = []
        st.session_state.advanced_messages.append({
            "role": "assistant", 
            "content": "Hello! I'm your advanced AI assistant. You can upload files (images, PDFs, documents) and I'll analyze them for you!"
        })

    # File upload section
    st.sidebar.subheader("Upload Files")
    uploaded_files = st.sidebar.file_uploader(
        "Upload images, documents, or text files",
        type=['png', 'jpg', 'jpeg', 'pdf', 'txt', 'docx'],
        accept_multiple_files=True,
        key="advanced_chat_files"
    )
    
    if uploaded_files:
        st.sidebar.write(f"Uploaded {len(uploaded_files)} file(s):")
        for file in uploaded_files:
            st.sidebar.write(f"- {file.name} ({file.type})")

    # Display chat messages
    for message in st.session_state.advanced_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # React to user input
    if prompt := st.chat_input("What would you like to know?", key="advanced_chat_input"):
        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Add user message to chat history
        st.session_state.advanced_messages.append({"role": "user", "content": prompt})
        
        # Get response from AI
        with st.spinner("Analyzing your files and thinking..."):
            try:
                response, updated_history = chat_with_ai(
                    prompt, 
                    st.session_state.advanced_messages,
                    uploaded_files if uploaded_files else None
                )
                
                # Display assistant response
                with st.chat_message("assistant"):
                    st.markdown(response)
                
                # Update chat history
                st.session_state.advanced_messages = updated_history
                
            except Exception as e:
                error_msg = f"Sorry, I encountered an error: {str(e)}"
                with st.chat_message("assistant"):
                    st.error(error_msg)
                st.session_state.advanced_messages.append({"role": "assistant", "content": error_msg})