import streamlit as st
import requests

st.set_page_config(page_title="Andrick AI", page_icon="🧠", layout="wide")

st.title("🧠 Andrick AI - Personal Knowledge OS")

st.sidebar.title("Configuration")
st.sidebar.info("System is starting up...")

# Chat UI
if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None

if prompt := st.chat_input("Ask Andrick AI..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    with st.chat_message("assistant"):
        try:
            # Connect to FastAPI backend
            payload = {"message": prompt}
            if st.session_state.conversation_id:
                payload["conversation_id"] = st.session_state.conversation_id
                
            res = requests.post("http://localhost:8000/api/chat", json=payload)
            data = res.json()
            response_text = data.get("response", "Error: No response format matched.")
            
            # Save conversation_id for persistent memory
            if "conversation_id" in data:
                st.session_state.conversation_id = data["conversation_id"]
                
        except Exception as e:
            response_text = f"Connection Error: Is the FastAPI backend running? ({e})"
            
        st.markdown(response_text)
        st.session_state.messages.append({"role": "assistant", "content": response_text})
