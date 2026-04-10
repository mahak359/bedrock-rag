"""
App 1: Simple Bedrock Knowledge Base Chat
Matches guide setup:
  - Region:   eu-north-1
  - KB ID:    DDSGHZ5O1L
  - Model:    eu.amazon.nova-2-lite-v1:0  (cross-region Nova Lite via eu. prefix)
  - S3 docs:  s3://sirca-policies/sirca_hr_policies.pdf

Run:
    pip install -r requirements.txt
    streamlit run rag_bedrock.py
"""

import os
import boto3
import streamlit as st
from dotenv import load_dotenv
from botocore.exceptions import ClientError, NoCredentialsError

load_dotenv()

# ── Config (matches your guide exactly) ──────────────────────────────────────
AWS_REGION        = os.getenv("AWS_REGION", "eu-north-1")
KNOWLEDGE_BASE_ID = os.getenv("KNOWLEDGE_BASE_ID", "DDSGHZ5O1L")
MODEL_ARN         = os.getenv("MODEL_ARN", "eu.amazon.nova-2-lite-v1:0")

# ── Page setup ────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Simple KB Chat", page_icon="💬", layout="centered")

st.title("💬 Simple Bedrock Knowledge Base Chat")
st.caption(f"Knowledge Base `{KNOWLEDGE_BASE_ID}` · Model `{MODEL_ARN}` · Region `{AWS_REGION}`")
st.write("Ask a question to your Amazon Bedrock Knowledge Base.")

# ── Sidebar — config info ─────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Config")
    st.code(f"Region:  {AWS_REGION}\nKB ID:   {KNOWLEDGE_BASE_ID}\nModel:   {MODEL_ARN}", language=None)
    st.divider()
    st.markdown("**Data Source**")
    st.code("s3://sirca-policies/sirca_hr_policies.pdf", language=None)
    st.divider()
    show_citations = st.toggle("Show source citations", value=True)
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
        if msg["role"] == "assistant" and show_citations and msg.get("citations"):
            with st.expander("📚 Sources", expanded=False):
                for i, c in enumerate(msg["citations"], 1):
                    st.markdown(f"**Source {i}:** `{c}`")

# ── Input ─────────────────────────────────────────────────────────────────────
question = st.chat_input("Enter your question…")

if question:
    # Show user message
    st.session_state.history.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    # Generate answer
    with st.chat_message("assistant"):
        with st.spinner("Searching knowledge base…"):
            try:
                client = boto3.client("bedrock-agent-runtime", region_name=AWS_REGION)

                response = client.retrieve_and_generate(
                    input={"text": question},
                    retrieveAndGenerateConfiguration={
                        "type": "KNOWLEDGE_BASE",
                        "knowledgeBaseConfiguration": {
                            "knowledgeBaseId": KNOWLEDGE_BASE_ID,
                            "modelArn": MODEL_ARN,
                        },
                    },
                )

                answer = response["output"]["text"]

                # Extract citation URIs from the response
                citations = []
                for citation in response.get("citations", []):
                    for ref in citation.get("retrievedReferences", []):
                        uri = (
                            ref.get("location", {})
                               .get("s3Location", {})
                               .get("uri", "")
                        )
                        if uri and uri not in citations:
                            citations.append(uri)

                st.markdown(answer)

                if show_citations and citations:
                    with st.expander("📚 Sources", expanded=False):
                        for i, c in enumerate(citations, 1):
                            st.markdown(f"**Source {i}:** `{c}`")

                st.session_state.history.append({
                    "role": "assistant",
                    "content": answer,
                    "citations": citations,
                })

            except NoCredentialsError:
                msg = "❌ No AWS credentials found. Attach the EC2 IAM role (`EC2BedrockRole`) to your instance."
                st.error(msg)
                st.session_state.history.append({"role": "assistant", "content": msg, "citations": []})

            except ClientError as e:
                code = e.response["Error"]["Code"]
                message = e.response["Error"]["Message"]
                if code == "ResourceNotFoundException":
                    err = f"❌ Knowledge Base `{KNOWLEDGE_BASE_ID}` not found. Check the ID and region."
                elif code == "AccessDeniedException":
                    err = f"❌ Access denied. Ensure your IAM role has `bedrock:RetrieveAndGenerate` permission."
                else:
                    err = f"❌ AWS error ({code}): {message}"
                st.error(err)
                st.session_state.history.append({"role": "assistant", "content": err, "citations": []})

            except Exception as e:
                err = f"❌ Unexpected error: {e}"
                st.error(err)
                st.session_state.history.append({"role": "assistant", "content": err, "citations": []})
