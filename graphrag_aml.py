from google import genai
import google.auth
from google.cloud import bigquery
from google.oauth2 import service_account
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from typing import List
from common.config import settings

scopes = [
    "https://www.googleapis.com/auth/generative-language",
    "https://www.googleapis.com/auth/cloud-platform",
]

 # 1. Provide the path to the downloaded key file
KEY_PATH = r"graphrag_app_cred.json"

# 2. Authenticate using the key
credentials = service_account.Credentials.from_service_account_file(KEY_PATH, scopes=scopes)
bq_client = bigquery.Client(project=settings.GCP_PROJECT_ID, credentials=credentials)

class FinGraphRetriever(BaseRetriever):

    project: str
    dataset: str

    def _get_relevant_documents(self, query: str) -> List[Document]:
        # 1. Vector Search
        vector_query = f"""
            SELECT id, audit_details
            FROM `{self.dataset}.AccountAudits`
            ORDER BY COSINE_DISTANCE(
                embedding,
                (
                    SELECT embedding
                    FROM AI.GENERATE_EMBEDDING(
                        MODEL `{self.dataset}.embedding_model`,
                        (SELECT @query AS content)
                    )
                )
            )
            LIMIT 1
        """
        res = bq_client.query(vector_query, job_config=bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("query", "STRING", query)]
        )).result()

        start_id = None
        audit_text = ""
        for row in res:
            start_id = row.id
            audit_text = row.audit_details

        if not start_id: return []

        # 2. Native Graph Traversal
        graph_query = f"""
            GRAPH `{self.dataset}.FinGraph`
            MATCH
              (sender_person:Person)-[:Owns]->(sender_acc:Account)
              -[tx:Transfers]->
              (a:Account)
              -[repays:Repays]->(l:Loan),
              (owner:Person)-[:Owns]->(a)
            WHERE a.id = @id
            RETURN
              owner.name as owner_name,
              a.type as account_type,
              sender_person.name as sender_name,
              tx.amount as transfer_amount,
              repays.amount as repayment_amount,
              l.id as loan_id
        """
        graph_res = bq_client.query(graph_query, job_config=bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("id", "INT64", start_id)]
        )).result()

        context_docs = [Document(page_content=f"Primary Audit Log (Target Account): {audit_text}")]
        sender_names = []
        for row in graph_res:
            sender_names.append(row['sender_name'])
            doc_str = (f"Account Owner: {row['owner_name']} (Account Type: {row['account_type']}). "
                       f"Received transfer of ${row['transfer_amount']} from {row['sender_name']}. "
                       f"Made loan repayment of ${row['repayment_amount']} to Loan {row['loan_id']}.")
            context_docs.append(Document(page_content=doc_str))

        if sender_names:
            names_list = "','".join(sender_names)
            sender_audit_query = f"""
                SELECT p.name, au.audit_details
                FROM `{self.dataset}.AccountAudits` au
                JOIN `{self.dataset}.Account` a ON au.id = a.id
                JOIN `{self.dataset}.PersonOwnAccount` poa ON a.id = poa.account_id
                JOIN `{self.dataset}.Person` p ON poa.id = p.id
                WHERE p.name IN ('{names_list}')
            """
            sender_audits = bq_client.query(sender_audit_query).result()
            for row in sender_audits:
                context_docs.append(Document(page_content=f"Audit Log for Sender {row['name']}: {row['audit_details']}"))

        return context_docs

if __name__ == "__main__":

    # Initialize the LLM and the Retriever
    # llm = client.models.get(model=settings.MODEL_NAME)
    llm = ChatGoogleGenerativeAI(model=settings.MODEL_NAME, temperature=0.2,credentials=credentials)
    retriever = FinGraphRetriever(project=settings.GCP_PROJECT_ID, dataset=settings.BQ_DATASET_ID)

    # Define the Prompt
    prompt = ChatPromptTemplate.from_template("""
    You are a Lead Fraud Analyst. Use the following audit logs and graph transaction history to answer the question.
    Your goal is to connect the dots between the entities and explain the flow of funds.
    If you see transfers from flagged users or shell companies, highlight the money laundering risk.

    Context: {context}

    Question: {question}

    Detailed Fraud Report:
    """)

    # Create the LangChain
    chain = (
        {"context": retriever , "question": lambda x: x}
        | prompt
        | llm
        | StrOutputParser()
    )

    # Execute the chain
    question = "Why is Menville's loan repayment at risk? Flag any suspicious activity if you notice."
    print(chain.invoke(question))