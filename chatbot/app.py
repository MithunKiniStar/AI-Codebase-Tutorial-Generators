import streamlit as st
import os
import sys
from datetime import datetime

# Load environment variables
def load_env():
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'env_bck')
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    os.environ[key] = value

load_env()

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from chatbot.core.rag_system import RAGSystem

# Page configuration
st.set_page_config(
    page_title="Ctrl + Alt + Document",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom CSS for clean Grok-style interface
st.markdown("""
<style>
    /* Import Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    /* Global styling */
    .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        background: #ffffff;
    }
    
    /* Hide sidebar completely */
    .css-1d391kg {
        display: none;
    }
    
    /* Main container */
    .main .block-container {
        padding-top: 2rem;
        padding-left: 2rem;
        padding-right: 2rem;
        max-width: 900px;
        margin: 0 auto;
        min-height: 100vh;
    }
    
    /* Logo/Title styling */
    .logo-container {
        text-align: center;
        margin-bottom: 2rem;
        position: relative;
        z-index: 10;
    }
    
    .logo-title {
        font-size: 2.5rem;
        font-weight: 600;
        color: #1a1a1a;
        margin: 0;
        letter-spacing: -0.02em;
    }
    
    /* Chat input positioning - simplified */
    .stChatInput {
        position: fixed !important;
        bottom: 20px !important;
        left: 50% !important;
        transform: translateX(-50%) !important;
        width: 100% !important;
        max-width: 800px !important;
        z-index: 1000 !important;
        padding: 0 2rem !important;
    }
    
    /* When no messages, center the input */
    .landing-mode .stChatInput {
        bottom: 40% !important;
    }
    
    .stChatInput > div {
        width: 100% !important;
    }
    
    .stChatInput > div > div > textarea {
        border-radius: 30px !important;
        border: 2px solid #e1e5e9 !important;
        background: #ffffff !important;
        font-size: 1.2rem !important;
        padding: 18px 25px !important;
        min-height: 60px !important;
        height: 60px !important;
        box-shadow: 0 4px 20px rgba(0,0,0,0.08) !important;
        color: #1a1a1a !important;
        width: 100% !important;
        resize: none !important;
    }
    
    .stChatInput > div > div > textarea:focus {
        border-color: #007aff !important;
        box-shadow: 0 0 0 4px rgba(0, 122, 255, 0.12) !important;
        outline: none !important;
    }
    
    .stChatInput > div > div > textarea::placeholder {
        color: #8e8e93 !important;
        font-size: 1.1rem !important;
    }
    
    /* Feature buttons container - simplified */
    .feature-buttons {
        display: flex;
        flex-wrap: wrap;
        gap: 1rem;
        justify-content: center;
        margin: 2rem auto;
        padding: 0 2rem;
        max-width: 800px;
    }
    
    .stButton > button {
        background: #f7f8fa !important;
        border: 1px solid #e1e5e9 !important;
        border-radius: 12px !important;
        padding: 12px 20px !important;
        color: #1a1a1a !important;
        font-weight: 500 !important;
        font-size: 0.9rem !important;
        transition: all 0.2s ease !important;
        min-width: 140px !important;
        height: 45px !important;
        white-space: nowrap !important;
    }
    
    .stButton > button:hover {
        background: #e8e9eb !important;
        border-color: #d1d5db !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1) !important;
    }
    
    /* Hide buttons in chat mode */
    .chat-mode .feature-buttons {
        display: none;
    }
    
    /* Chat messages styling */
    .chat-container {
        max-width: 800px;
        margin: 0 auto 120px auto;
        padding: 0 2rem;
        position: relative;
        z-index: 1;
    }
    
    .stChatMessage {
        border-radius: 16px;
        margin: 1rem 0;
        padding: 1.5rem;
        max-width: 85%;
        word-wrap: break-word;
        overflow-wrap: break-word;
    }
    
    /* User message */
    .stChatMessage[data-testid="user"] {
        background: #007aff;
        color: white;
        margin-left: auto;
        margin-right: 0;
    }
    
    /* Assistant message */
    .stChatMessage[data-testid="assistant"] {
        background: #f7f8fa;
        border: 1px solid #e1e5e9;
        color: #1a1a1a;
        margin-left: 0;
        margin-right: auto;
    }
    
    /* Sources styling */
    .sources-container {
        background: #f0f4f8;
        border: 1px solid #e1e5e9;
        border-radius: 12px;
        padding: 1rem;
        margin: 1rem 0;
        word-wrap: break-word;
        overflow-wrap: break-word;
    }
    
    .sources-header {
        font-weight: 600;
        color: #1a1a1a;
        margin-bottom: 0.5rem;
        font-size: 0.95rem;
    }
    
    /* Landing page spacing */
    .landing-spacing {
        height: 40vh;
        min-height: 300px;
    }
    
    /* Hide Streamlit elements */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .stDeployButton {display: none;}
    
    /* Responsive */
    @media (max-width: 768px) {
        .main .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
        }
        
        .logo-title {
            font-size: 2rem;
        }
        
        .feature-buttons {
            padding: 0 1rem;
        }
        
        .stChatMessage {
            max-width: 95%;
        }
        
        .stChatInput {
            padding: 0 1rem !important;
        }
        
        .chat-container {
            padding: 0 1rem;
        }
    }
</style>

<script>
// Simple layout management
function updateLayout() {
    const chatMessages = document.querySelectorAll('.stChatMessage');
    const mainContainer = document.querySelector('.main .block-container');
    
    if (chatMessages.length > 0) {
        mainContainer.classList.add('chat-mode');
        mainContainer.classList.remove('landing-mode');
    } else {
        mainContainer.classList.add('landing-mode');
        mainContainer.classList.remove('chat-mode');
    }
}

// Update layout when content changes
new MutationObserver(updateLayout).observe(document.body, {
    childList: true,
    subtree: true
});

// Initial setup
document.addEventListener('DOMContentLoaded', updateLayout);
</script>
""", unsafe_allow_html=True)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

if "rag_system" not in st.session_state:
    try:
        st.session_state.rag_system = RAGSystem(
            vector_db_path="./vector_db",
            output_folder="output/E-Commerce-Microservice-master"
        )
    except Exception as e:
        st.error(f"Failed to initialize RAG system: {e}")
        st.stop()

# Clean Grok-style interface
if not st.session_state.messages:
    # Landing page view
    st.markdown("""
    <div class="logo-container">
        <h1 class="logo-title">Ctrl + Alt + Document</h1>
    </div>
    """, unsafe_allow_html=True)
    
    # Feature buttons - simplified
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        if st.button("🔐 JWT Security", key="jwt_btn"):
            st.session_state.messages.append({
                "role": "user", 
                "content": "How is JWT token validation implemented in the shared-token-validation-lib?"
            })
            st.rerun()
    
    with col2:
        if st.button("🌐 API Gateway", key="api_btn"):
            st.session_state.messages.append({
                "role": "user", 
                "content": "How does the API Gateway work in our project?"
            })
            st.rerun()
    
    with col3:
        if st.button("🔄 Inter-Service", key="inter_btn"):
            st.session_state.messages.append({
                "role": "user", 
                "content": "How do microservices communicate using Feign clients?"
            })
            st.rerun()
    
    with col4:
        if st.button("⚙️ Configuration", key="config_btn"):
            st.session_state.messages.append({
                "role": "user", 
                "content": "How does centralized configuration management work?"
            })
            st.rerun()
    
    with col5:
        if st.button("🏗️ Architecture", key="arch_btn"):
            st.session_state.messages.append({
                "role": "user", 
                "content": "What are the main microservices architecture patterns used?"
            })
            st.rerun()
    
    # Add spacing for the search bar
    st.markdown('<div style="height: 30vh;"></div>', unsafe_allow_html=True)

else:
    # Chat view - simplified
    st.markdown("""
    <div class="logo-container">
        <h1 class="logo-title">Ctrl + Alt + Document</h1>
    </div>
    """, unsafe_allow_html=True)
    
    # Display messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            
            # Display sources for assistant messages
            if message["role"] == "assistant" and "sources" in message:
                if message["sources"]:
                    st.markdown("**📚 Sources & References:**")
                    for source in message["sources"]:
                        if isinstance(source, str):
                            st.markdown(f"• {source}")
                        else:
                            st.write(f"**{source['file_path']}**")
                            if source.get('title'):
                                st.write(f"*{source['title']}*")
                            st.write(f"```\n{source['content']}\n```")
                            st.divider()

# Main chat input (always visible)
if prompt := st.chat_input("What do you want to know?"):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.rerun()

# Process the last message if it's from user and no assistant response yet
if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
    # Get the user's question
    user_question = st.session_state.messages[-1]["content"]
    
    # Add a temporary status message
    with st.chat_message("assistant"):
        status_placeholder = st.empty()
        status_placeholder.markdown("🤔 **Thinking...**")
        
        try:
            # Get chat history for context
            chat_history = []
            for msg in st.session_state.messages[:-1]:  # Exclude current message
                chat_history.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
            
            # Get response from RAG system
            result = st.session_state.rag_system.get_response(user_question, chat_history)
            
            # Store complete message with sources
            assistant_message = {
                "role": "assistant",
                "content": result["answer"],
                "sources": result.get("sources", [])
            }
            st.session_state.messages.append(assistant_message)
            
            # Clear the status message and rerun to display the response
            status_placeholder.empty()
            st.rerun()
            
        except Exception as e:
            error_message = f"Sorry, I encountered an error: {str(e)}"
            st.session_state.messages.append({
                "role": "assistant",
                "content": error_message,
                "sources": []
            })
            status_placeholder.empty()
            st.rerun()

# Clean footer
st.markdown("""
<div style='position: fixed; bottom: 0; left: 0; right: 0; background: rgba(255,255,255,0.95); backdrop-filter: blur(10px); text-align: center; padding: 0.5rem; border-top: 1px solid #e1e5e9;'>
    <small style="color: #8e8e93;">Ctrl + Alt + Document | Powered by AWS Bedrock</small>
</div>
""", unsafe_allow_html=True) 