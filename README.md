# Bedrock RAG — Quick Start Guide

Matches your instructor's notebook exactly.

---

## What you have

| File | Purpose |
|---|---|
| `app1_bedrock/rag_bedrock.py` | Retrieve **and** generate via Bedrock Nova Lite |
| `app2_gemini/rag_bedrock_retreive.py` | Retrieve via Bedrock, generate via Gemini 2.5 Flash |
| `.env` | Your credentials/config (never commit this to git) |
| `requirements.txt` | All Python dependencies |

---

## Step 1 — Complete the AWS setup from your notebook

Follow Parts 1–3 from the notebook:

### Part 1: IAM Role
```
IAM → Roles → Create role
  Trusted entity: AWS Service → Amazon Bedrock Agentcore
  Policies: AmazonS3FullAccess, AmazonBedrockFullAccess, IAMFullAccess
  Role name: bedrockRAG
```

### Part 2: Upload document to S3
```bash
# Create bucket (already done if you followed the notebook)
# aws s3 mb s3://sirca-policies --region eu-north-1

# Upload your HR policy PDF
aws s3 cp sirca_hr_policies.pdf s3://sirca-policies/
```

### Part 3: Create Knowledge Base
```
Bedrock Console → Knowledge Bases → Create
  Name: knowledgebaseRAG
  Data source: datasourceRAG → s3://sirca-policies/sirca_hr_policies.pdf
  Embedding: Amazon Titan Text Embeddings V2
  Vector store: Amazon S3 Vector Store
  → Sync the data source after creation
```

Your **Knowledge Base ID** will be `DDSGHZ5O1L` (already set in `.env`).

---

## Step 2 — Local setup

```bash
# Install dependencies
pip install -r requirements.txt

# Edit .env — add your Gemini key if using App 2
nano .env
```

---

## Step 3 — Run the apps

**App 1 — Bedrock Nova Lite (simplest)**
```bash
streamlit run app1_bedrock/rag_bedrock.py
```

**App 2 — Bedrock retrieve + Gemini generate**
```bash
streamlit run app2_gemini/rag_bedrock_retreive.py
```

---

## Step 4 — Deploy on EC2 (Part 5 from notebook)

### Attach IAM role to your EC2 instance
```
EC2 Console → Instances → Your instance
  Actions → Security → Modify IAM role
  Select: EC2BedrockRole  (or bedrockRAG)
  → Update IAM role
```

Once the role is attached, **no AWS keys are needed** on the server — boto3 picks up credentials automatically from the instance metadata.

### Install on EC2
```bash
# SSH into your instance
ssh -i your-key.pem ubuntu@YOUR_EC2_IP

# Install Python and pip
sudo apt update && sudo apt install -y python3-pip

# Copy your project files (from local machine)
scp -i your-key.pem -r ./rag-guide ubuntu@YOUR_EC2_IP:~/

# On EC2 — install deps and run
cd ~/rag-guide
pip install -r requirements.txt
streamlit run app1_bedrock/rag_bedrock.py --server.port 8501 --server.address 0.0.0.0
```

Access at: `http://YOUR_EC2_PUBLIC_IP:8501`

> **Security group**: open port 8501 (TCP, inbound) for your IP.

---

## Differences between App 1 and App 2

| | App 1 | App 2 |
|---|---|---|
| Retrieval | Bedrock KB | Bedrock KB |
| Generation | Amazon Nova Lite (via Bedrock) | Google Gemini 2.5 Flash |
| API calls | 1 (`retrieve_and_generate`) | 2 (`retrieve` then Gemini) |
| Extra key needed | No | Yes (`gemini_key` in `.env`) |
| Cost | Bedrock only | Bedrock + Google AI |
| Control | Less (Bedrock manages prompt) | More (you write the prompt) |

---

## Common errors

| Error | Fix |
|---|---|
| `NoCredentialsError` | EC2 IAM role not attached, or running locally without `aws configure` |
| `ResourceNotFoundException` | Wrong `KNOWLEDGE_BASE_ID` or wrong region in `.env` |
| `AccessDeniedException` | IAM role missing `bedrock:RetrieveAndGenerate` or `bedrock:Retrieve` |
| `ValidationException` on model ARN | Model not enabled in Bedrock console → Model Access → Request access |
| Gemini `UNAUTHENTICATED` | `gemini_key` missing or wrong in `.env` |
