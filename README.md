# Anti-Money Laundering & Fraud Prevention with BigQuery GraphRAG

This project implements the Google Cloud Codelab for detecting suspicious financial activity using BigQuery GraphRAG. It combines graph traversal with vector similarity search to investigate transactions, account ownership, and repayment behavior in a fraud scenario.

The sample is designed to help answer questions like:
- Which party is connected to the suspicious account?
- Who transferred funds into the account?
- Is the activity part of a larger laundering pattern?
- Why does a loan repayment look risky or abnormal?

## What this project does

The solution builds a fraud investigation workflow around a financial graph in BigQuery:
- `Person` nodes represent individuals
- `Account` nodes represent bank accounts
- `Loan` nodes represent loans
- `Transfers` and `Repays` edges capture monetary movement
- audit log text is embedded and matched with vector search
- the retriever combines semantic search and graph traversal to build context for an LLM

This pattern mirrors the codelab workflow from Google: create a property graph, generate embeddings for audit records, traverse connected entities, and use Gemini to explain suspicious money flows.

## Project structure

- `graphrag_aml.py` - Core GraphRAG implementation with the custom retriever and LLM-powered fraud analysis
- `main.py` - Simple entry point for the project
- `common/config.py` - Environment configuration loader
- `.env` - Local environment variables for BigQuery and Gemini
- `graphrag_app_cred.json` - Google Cloud service account credentials used to authenticate to BigQuery

## Architecture overview

The application follows the BigQuery GraphRAG pattern:

1. Load and embed audit log text for accounts and related actors
2. Search for the most relevant account audit using vector similarity
3. Traverse the financial graph around the target account
4. Pull related entities and transfers through graph queries
5. Pass the graph context and logs to a Gemini-based fraud analyst
6. Generate a narrative investigation report for suspicious transactions

## Prerequisites

Before running the project, make sure you have:

- A Google Cloud project with billing enabled
- BigQuery enabled
- Vertex AI or Gemini access enabled
- A service account JSON key for the project
- Python 3.12+
- Access to the `fingraph_rag` dataset or the equivalent dataset created in the codelab

## Setup

### 1. Clone and install dependencies

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -U pip
pip install -e .
```

Or with `uv`:

```bash
uv sync
```

### 2. Configure environment variables

Create or update `.env` with values aligned to your environment:

```env
GCP_PROJECT_ID="your-project-id"
REGION="us-central1"
BQ_DATASET_ID="fingraph_rag"
MODEL_NAME="gemini-2.5-flash"
GEMINI_API_KEY="your-gemini-api-key"
```

The project expects `common/config.py` to read these values using `pydantic-settings`.

### 3. Add service account credentials

Place your Google Cloud service account JSON file in the project root as:

```text
graphrag_app_cred.json
```

Then confirm the credentials are referenced in `graphrag_aml.py`:

```python
KEY_PATH = r"graphrag_app_cred.json"
```

## Running the project

Run the main GraphRAG workflow:

```bash
python graphrag_aml.py
```

This executes a retriever that:
- finds the most relevant account audit by similarity
- walks the transaction graph to related accounts and loan activity
- assembles evidence from both graph and text sources
- sends the context to Gemini for fraud analysis

Example question in the sample:

```python
question = "Why is Menville's loan repayment at risk? Flag any suspicious activity if you notice."
```

## Data model and investigation pattern

The codelab uses a financial schema designed for fraud detection. A typical investigation includes:

- account ownership and customer profiles
- incoming transfers from suspicious sources
- repayments against active loans
- repeated account patterns indicating laundering behavior
- textual audit logs describing unusual customer activity

The retriever purposely blends two sources of evidence:
- semantic retrieval from audit embeddings
- structural retrieval from the graph relationships

This is especially important in AML use cases because suspicious behavior is often not visible from a single table row alone.

## Clean up

To avoid ongoing cloud costs, clean up the dataset and any created BigQuery resources after use, as described in the original codelab.

Typical cleanup commands are:

```bash
bq rm -r -f YOUR_PROJECT_ID:fingraph_rag
```

and remove any Cloud Resource Connection you created for Vertex AI if applicable.

## References

- Google Codelab: [Anti-Money Laundering & Fraud Prevention with BigQuery GraphRAG](https://codelabs.developers.google.com/codelabs/graphrag-with-bigquery?hl=en#10)
- Google BigQuery GraphRAG documentation
- Gemini API and BigQuery integration guides

## Notes

This repo is a local implementation starter based on the codelab and is intended to be adapted to your own dataset, service account, and investigation logic as needed.
