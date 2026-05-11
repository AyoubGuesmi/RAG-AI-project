import streamlit as st
from PyPDF2 import PdfReader
from langchain_classic.text_splitter import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
import google.generativeai as genai
from langchain_classic.vectorstores import FAISS
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_classic.chains.question_answering import load_qa_chain
from langchain_classic.prompts import PromptTemplate
from langchain_core.tools import tool
from tools import save_summary, generate_quiz
import os
import json
from dotenv import load_dotenv
from htmlTemplates import css, bot_template, user_template

load_dotenv()

st.set_page_config(page_title="Assistant d'Analyse de Documents", page_icon="🤖", layout="wide")
st.write(css, unsafe_allow_html=True)

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "processed_docs" not in st.session_state:
    st.session_state.processed_docs = {}

def load_persistent_data():
    if not os.path.exists(".processed_data"):
        os.makedirs(".processed_data")
    
    # Load files from disk into session state
    files = os.listdir(".processed_data")
    for f in files:
        if f.endswith(".txt"):
            doc_name = f[:-4] # Remove .txt
            if doc_name not in st.session_state.processed_docs:
                with open(os.path.join(".processed_data", f), "r", encoding="utf-8") as file:
                    st.session_state.processed_docs[doc_name] = file.read()

# Load at startup
load_persistent_data()

with st.sidebar:
    st.title("Settings")
    # Load API Key from .env or user input
    api_key = os.getenv("GOOGLE_API_KEY", "")
    
    if not api_key:
        api_key = st.text_input("Enter your Google API Key:", type="password", key="api_key_input")
        if api_key:
            os.environ["GOOGLE_API_KEY"] = api_key
    else:
        st.success("Clé API chargée depuis le fichier .env")


def get_pdf_text(pdf_docs):
    new_docs = {}
    for pdf in pdf_docs:
        pdf_reader = PdfReader(pdf)
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text()
        new_docs[pdf.name] = text
    return new_docs

def get_text_chunks(text, filename):
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=10000, chunk_overlap=1000)
    chunks = text_splitter.split_text(text)
    # Return list of strings, metadata will be added in get_vector_store
    return chunks

def get_vector_store(api_key):
    all_chunks = []
    all_metadatas = []
    
    for filename, text in st.session_state.processed_docs.items():
        chunks = get_text_chunks(text, filename)
        all_chunks.extend(chunks)
        all_metadatas.extend([{"source": filename}] * len(chunks))
    
    if not all_chunks:
        if os.path.exists(".faiss_index"):
            # Clean up if no docs left
            import shutil
            shutil.rmtree(".faiss_index", ignore_errors=True)
        return

    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001", google_api_key=api_key)
    vector_store = FAISS.from_texts(all_chunks, embedding=embeddings, metadatas=all_metadatas)
    vector_store.save_local(".faiss_index")

def get_conversational_chain():
    prompt_template = """
    Répondez à la question aussi précisément que possible à partir du contexte fourni. Assurez-vous de donner tous les détails.
    Si la réponse n'est pas dans le contexte fourni, dites simplement "La réponse n'est pas disponible dans le contexte",
    ne donnez pas de fausse réponse.\n\n
    Contexte:\n {context}?\n
    Question: \n{question}\n

    Réponse:
    """
    model = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.3, google_api_key=api_key)
    prompt = PromptTemplate(template=prompt_template, input_variables=["context", "question"])
    chain = load_qa_chain(model, chain_type="stuff", prompt=prompt)
    return chain

# --- Définition des Outils (Tools) ---

@tool
def tool_save_summary(content: str, filename: str):
    """Génère un fichier PDF (.pdf) contenant un résumé ou tout autre contenu textuel."""
    return save_summary(content, filename)

@tool
def tool_generate_quiz(quiz_json: str, filename: str):
    """Génère un fichier HTML interactif contenant un quiz. 
    Le format JSON attendu est une liste d'objets : [{'question': '...', 'options': ['...', '...'], 'correct_answer': 0}]"""
    return generate_quiz(quiz_json, filename)

def user_input(user_question, api_key, focus_docs):
    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001", google_api_key=api_key)
    
    if not os.path.exists(".faiss_index"):
        st.session_state.chat_history.append({"role": "user", "content": user_question})
        st.session_state.chat_history.append({"role": "bot", "content": "Ma base de connaissances est actuellement vide. Veuillez télécharger des documents PDF dans la barre latérale et cliquer sur 'Traiter les documents' pour que je puisse vous aider !"})
        return

    new_db = FAISS.load_local(".faiss_index", embeddings, allow_dangerous_deserialization=True)
    
    # Récupération du contexte via RAG
    if focus_docs and "Tous les documents" not in focus_docs:
        docs = new_db.similarity_search(user_question, k=4, filter={"source": focus_docs})
    else:
        docs = new_db.similarity_search(user_question, k=4)
    
    context = "\n\n".join([doc.page_content for doc in docs])
    
    # Configuration du modèle avec outils
    model = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.3, google_api_key=api_key)
    tools = [tool_save_summary, tool_generate_quiz]
    model_with_tools = model.bind_tools(tools)
    
    # Construction du prompt système
    system_prompt = f"""
    Vous êtes un assistant intelligent spécialisé dans l'analyse de documents.
    Voici le contexte extrait des documents :
    {context}
    
    Instructions :
    1. Répondez aux questions en utilisant UNIQUEMENT le contexte fourni.
    2. Si l'utilisateur demande un RÉSUMÉ dans un fichier, utilisez l'outil `tool_save_summary` pour générer un PDF.
    3. Si l'utilisateur demande un QUIZ, utilisez l'outil `tool_generate_quiz`.
    4. Répondez toujours en Français.
    """
    
    messages = [
        ("system", system_prompt),
        ("user", user_question)
    ]
    
    response = model_with_tools.invoke(messages)
    
    # Gestion de la réponse (Texte ou Tool Call)
    final_text = ""
    if response.tool_calls:
        for tool_call in response.tool_calls:
            if tool_call["name"] == "tool_save_summary":
                result = tool_save_summary.invoke(tool_call["args"])
                final_text += f"\n✅ {result}"
            elif tool_call["name"] == "tool_generate_quiz":
                result = tool_generate_quiz.invoke(tool_call["args"])
                final_text += f"\n✅ {result}"
    else:
        if isinstance(response.content, list):
            final_text = "".join([part.get("text", "") if isinstance(part, dict) else str(part) for part in response.content])
        else:
            final_text = response.content
    
    # Mise à jour de l'historique
    st.session_state.chat_history.append({"role": "user", "content": user_question})
    st.session_state.chat_history.append({"role": "bot", "content": final_text})

def main():
    st.header("Analyseur de Documents IA 🤖")
    st.markdown("---")

    # Display Chat History
    for message in st.session_state.chat_history:
        if message["role"] == "user":
            st.write(user_template.replace("{{MSG}}", message["content"]), unsafe_allow_html=True)
        else:
            st.write(bot_template.replace("{{MSG}}", message["content"]), unsafe_allow_html=True)

    # Focus Filtering
    focus_docs = []
    if st.session_state.processed_docs:
        st.markdown("---")
        st.subheader("Recherche Ciblée")
        options = ["Tous les documents"] + list(st.session_state.processed_docs.keys())
        focus_docs = st.multiselect("Concentrer la conversation sur :", options, default="Tous les documents")

    user_question = st.chat_input("Posez une question sur vos documents...")
    
    if user_question:
        if api_key:
            user_input(user_question, api_key, focus_docs)
            st.rerun()
        else:
            st.warning("Veuillez entrer votre clé API Google dans la barre latérale pour commencer à discuter !")

    with st.sidebar:
        st.markdown("---")
        st.title("Base de Connaissances")
        
        # Document Manager
        if st.session_state.processed_docs:
            st.write("Documents actuels :")
            for doc_name in list(st.session_state.processed_docs.keys()):
                col1, col2 = st.columns([0.8, 0.2])
                col1.text(f"📄 {doc_name[:20]}...")
                if col2.button("🗑️", key=f"del_{doc_name}"):
                    # Remove from disk
                    file_path = os.path.join(".processed_data", f"{doc_name}.txt")
                    if os.path.exists(file_path):
                        os.remove(file_path)
                    # Remove from state
                    del st.session_state.processed_docs[doc_name]
                    get_vector_store(api_key)
                    st.rerun()
            st.markdown("---")

        pdf_docs = st.file_uploader("Téléchargez vos fichiers PDF", accept_multiple_files=True, key="pdf_uploader")
        if st.button("Traiter les documents", key="process_button"):
            if not api_key:
                st.warning("Veuillez d'abord entrer votre clé API !")
            elif not pdf_docs:
                st.warning("Veuillez télécharger au moins un fichier PDF !")
            else:
                with st.spinner("Analyse des documents..."):
                    new_docs_text = get_pdf_text(pdf_docs)
                    # Save to disk for persistence
                    for name, text in new_docs_text.items():
                        with open(os.path.join(".processed_data", f"{name}.txt"), "w", encoding="utf-8") as f:
                            f.write(text)
                    
                    st.session_state.processed_docs.update(new_docs_text)
                    get_vector_store(api_key)
                    st.success("Base de connaissances mise à jour !")
                    st.rerun()

if __name__ == "__main__":
    main()
