"""
App 2: Bedrock KB Retrieval + Gemini 2.5 Flash Generation
Matches guide setup:
  - AWS Region:  eu-north-1
  - KB ID:       DDSGHZ5O1L
  - Retrieval:   Amazon Bedrock retrieve() — 5 semantic chunks
  - Generation:  Google Gemini 2.5 Flash

.env file required:
    AWS_REGION=eu-north-1
    KNOWLEDGE_BASE_ID=DDSGHZ5O1L
    gemini_key=YOUR_GEMINI_API_KEY

Run:
    pip install -r requirements.txt
    streamlit run rag_bedrock_retreive.py
"""

import os
import boto3
import streamlit as st
from google import genai
from dotenv import load_dotenv
from botocore.exceptions import ClientError, NoCredentialsError

load_dotenv()

# ── Config ────────────────────────────────────────────────────────────────────
AWS_REGION        = os.getenv("AWS_REGION", "eu-north-1")
KNOWLEDGE_BASE_ID = os.getenv("KNOWLEDGE_BASE_ID", "DDSGHZ5O1L")
GEMINI_API_KEY    = os.getenv("gemini_key", "")
NUM_RESULTS       = 5

# Set Gemini key in env (required by google-genai SDK)
if GEMINI_API_KEY:
    os.environ["GEMINI_API_KEY"] = GEMINI_API_KEY

# ── Page setup ────────────────────────────────────────────────────────────────
st.set_page_config(page_title="KB + Gemini Chat", page_icon="🤖", layout="centered")

st.title("🤖 Bedrock KB + Gemini 2.5 Flash")
st.caption("Retrieval: Amazon Bedrock Knowledge Base · Generation: Google Gemini 2.5 Flash")
st.write("This app retrieves context from Amazon Bedrock Knowledge Base and uses Gemini 2.5 Flash to answer.")

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Config")
    st.code(
        f"AWS Region: {AWS_REGION}\n"
        f"KB ID:      {KNOWLEDGE_BASE_ID}\n"
        f"Retrieval:  {NUM_RESULTS} chunks\n"
        f"Generator:  gemini-2.5-flash",
        language=None,
    )
    st.divider()

    # Gemini key input if not in .env
    if not GEMINI_API_KEY:
        st.warning("⚠️ `gemini_key` not found in `.env`")
        runtime_key = st.text_input("Enter Gemini API Key", type="password")
        if runtime_key:
            os.environ["GEMINI_API_KEY"] = runtime_key
    else:
        st.success("✅ Gemini API key loaded from `.env`")

    st.divider()
    show_context = st.toggle("Show retrieved context", value=True)
    num_results  = st.slider("Chunks to retrieve", 1, 10, NUM_RESULTS)
    if st.button("🗑️ Clear history"):
        st.session_state.history = []
        st.rerun()

# ── Session history ───────────────────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []

# ── Display existing chat ─────────────────────────────────────────────────────
for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"] == "assistant" and show_context and msg.get("context"):
            with st.expander("📄 Retrieved context", expanded=False):
                st.text(msg["context"])

# ── Input ─────────────────────────────────────────────────────────────────────
question = st.chat_input("Enter your question…")

if question:
    st.session_state.history.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        context = ""
        answer  = ""

        # Step 1: Retrieve from Bedrock KB
        with st.spinner("🔍 Retrieving from Bedrock Knowledge Base…"):
            try:
                bedrock = boto3.client("bedrock-agent-runtime", region_name=AWS_REGION)

                kb_response = bedrock.retrieve(
                    knowledgeBaseId=KNOWLEDGE_BASE_ID,
                    retrievalQuery={"text": question},
                    retrievalConfiguration={
                        "vectorSearchConfiguration": {
                            "numberOfResults": num_results,
                        }
                    },
                )

                chunks = []
                for item in kb_response.get("retrievalResults", []):
                    text = item.get("content", {}).get("text", "")
                    if text:
                        chunks.append(text)

                context = "\n\n---\n\n".join(chunks)

                if not context:
                    st.warning("⚠️ No relevant chunks retrieved from the Knowledge Base.")

            except NoCredentialsError:
                answer = "❌ No AWS credentials. Attach the EC2 IAM role (`EC2BedrockRole`)."
                st.error(answer)

            except ClientError as e:
                code = e.response["Error"]["Code"]
                if code == "ResourceNotFoundException":
                    answer = f"❌ Knowledge Base `{KNOWLEDGE_BASE_ID}` not found."
                elif code == "AccessDeniedException":
                    answer = "❌ Access denied — check IAM role has `bedrock:Retrieve` permission."
                else:
                    answer = f"❌ AWS error ({code}): {e.response['Error']['Message']}"
                st.error(answer)

        # Step 2: Generate with Gemini (only if retrieval succeeded)
        if context and not answer:
            with st.spinner("✨ Generating answer with Gemini 2.5 Flash…"):
                try:
                    prompt = f"""Answer the user's question using only the context below.
If the answer is not in the context, say "I don't have that information in the knowledge base."

Context:
{context}

Question:
{question}
"""
                    gemini_client = genai.Client()
                    response = gemini_client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=prompt,
                    )
                    answer = response.text

                except Exception as e:
                    answer = f"❌ Gemini error: {e}"
                    st.error(answer)

        if answer:
            st.markdown(answer)

        if show_context and context:
            with st.expander("📄 Retrieved context", expanded=False):
                st.text(context)

        st.session_state.history.append({
            "role": "assistant",
            "content": answer or "No answer generated.",
            "context": context,
        })
