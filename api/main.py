from fastapi import FastAPI, UploadFile, File, HTTPException
from pathlib import Path
from qdrant_client import QdrantClient
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain_community.document_loaders import DirectoryLoader, TextLoader, S3DirectoryLoader, PyPDFLoader, Docx2txtLoader
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.chat_models import init_chat_model
from langchain.agents import create_agent
from pydantic import BaseModel
from langchain_core.tools import tool
import os
import pandas as pd

app = FastAPI()
url = "http://vector_db:6333"
client = QdrantClient(url=url)

embeddings = OpenAIEmbeddings(
    model="text-embedding-3-small",  # or "qwen/qwen3-embedding-8b", etc.
    openai_api_key=os.environ["OPENROUTER_API_KEY"],
    openai_api_base="https://openrouter.ai/api/v1",    
    )

UPLOAD_DIR = Path("/app/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

@app.get("/")
async def read_root():
    return {"message": "Hello, FastAPI!"}


@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/upload")
async def upload_files(files: list[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")

    saved = []
    for file in files:
        # Strip any path components from the filename to provent path traversal
        safe_name = Path(file.filename).name
        if not safe_name:
            continue

        dest = UPLOAD_DIR / safe_name

        # Stream to disk in chunks so large files don't blow up memory
        with dest.open("wb") as f:
            while chunk := await file.read(1024 * 1024): # 1 MB chunks
                f.write(chunk)

        saved.append({
            "filename": safe_name,
            "size_bytes": dest.stat().st_size,
            "path": str(dest),
        })        

    return {"uploaded": saved, "count": len(saved)}

@app.post("/upload_csv")
async def upload_csv(file: UploadFile = File(...)):
    safe_name = Path(file.filename).name

    if not safe_name.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are allowed")

    dest = UPLOAD_DIR / safe_name

    with dest.open("wb") as f:
        while chunk := await file.read(1024 * 1024):
            f.write(chunk)

    try:
        df = pd.read_csv(dest, encoding="latin1")
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"CSV could not be read: {type(e).__name__}: {e}"
        )

    required_columns = ["Sales", "Profit", "Order ID", "Category", "Region", "Segment", "Sub-Category", "Discount"]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Missing required columns",
                "missing_columns": missing_columns,
                "available_columns": list(df.columns)
            }
        )

    total_sales = round(float(df["Sales"].sum()), 2)
    total_profit = round(float(df["Profit"].sum()), 2)
    total_orders = int(df["Order ID"].nunique())

    category_profit = df.groupby("Category")["Profit"].sum().sort_values(ascending=False)
    category_sales = df.groupby("Category")["Sales"].sum().sort_values(ascending=False)
    region_sales = df.groupby("Region")["Sales"].sum().sort_values(ascending=False)
    region_profit = df.groupby("Region")["Profit"].sum().sort_values(ascending=False)

    best_category = category_profit.idxmax()
    worst_category = category_profit.idxmin()
    best_region = region_sales.idxmax()

    segment_profit = df.groupby("Segment")["Profit"].sum().sort_values(ascending=False)
    segment_sales = df.groupby("Segment")["Sales"].sum().sort_values(ascending=False)
    sub_category_profit = df.groupby("Sub-Category")["Profit"].sum().sort_values(ascending=False)
    discount_analysis = df.groupby("Category")[["Discount", "Profit"]].mean().sort_values(by="Profit", ascending=False)

    documents_for_ingest = [
        f"""
        Sales Overview:
        Total sales is {total_sales}.
        Total profit is {total_profit}.
        Total number of orders is {total_orders}.
        The most profitable category is {best_category}.
        The least profitable category is {worst_category}.
        The region with the highest sales is {best_region}.
        """,

        f"""
        Category Analysis:
        Profit by category:
        {category_profit.to_string()}

        Sales by category:
        {category_sales.to_string()}

        The strongest category by profit is {best_category}.
        The weakest category by profit is {worst_category}.
        """,

        f"""
        Region Analysis:
        Sales by region:
        {region_sales.to_string()}

        Profit by region:
        {region_profit.to_string()}

        The strongest region by sales is {best_region}.
        """,

        f"""
        Segment Analysis:
        Profit by customer segment:
        {segment_profit.to_string()}

        Sales by customer segment:
        {segment_sales.to_string()}
        """,

        f"""
        Sub-Category Analysis:
        Profit by sub-category:
        {sub_category_profit.to_string()}
        """,

        f"""
        Discount and Profit Analysis:
        Average discount and average profit by category:
        {discount_analysis.to_string()}

        Business insight:
        Categories with lower profit should be reviewed for pricing, discount, and operational strategy.
        Furniture is the weakest category by profit and should be analyzed carefully.
        Technology is the strongest category by profit and can be prioritized for growth.
        """
    ]

    chunker = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100
    )

    chunks = chunker.create_documents(documents_for_ingest)

    QdrantVectorStore.from_documents(
        chunks,
        embeddings,
        url=url,
        prefer_grpc=True,
        collection_name="sales_collection",
    )

    return {
        "message": "CSV uploaded, analyzed and ingested successfully",
        "filename": safe_name,
        "rows": len(df),
        "columns": list(df.columns),
        "total_sales": total_sales,
        "total_profit": total_profit,
        "total_orders": total_orders,
        "best_category_by_profit": best_category,
        "worst_category_by_profit": worst_category,
        "best_region_by_sales": best_region,
        "chunks_ingested": len(chunks),
    }

   
@app.get("/uploads")
def list_uploads():
    return {"files": [p.name for p in UPLOAD_DIR.iterdir() if p.is_file()]}

@app.delete("/uploads")
def clean_uploads():
    deleted = []
    errors = []

    for item in UPLOAD_DIR.iterdir():
        try:
            if item.is_file() or item.is_symlink():
                item.unlink()
                deleted.append(item.name)
            elif item.is_dir():
                import shutil
                shutil.rmtree(item)
                deleted.append(item.name + "/")
        except Exception as e:
            errors.append({"name": item.name, "error": str(e)})

    return {
        "deleted": deleted,
        "count": len(deleted),
        "errors": errors,
    }

LOADER_BY_EXT = {
    ".pdf": lambda p: PyMuPDFLoader(p),
    ".docx": lambda p: Docx2txtLoader(p),
    ".txt": lambda p: TextLoader(p, autodetect_encoding=True),
    ".md": lambda p: TextLoader(p, autodetect_encoding=True),
}             

@app.post("/ingest")
async def ingest_docs(chunk_size: int = 500, chunk_overlap: int = 100):
    chunk_size = int(chunk_size)
    chunk_overlap = int(chunk_overlap)

    documents = []
    loaded = []
    skipped = []

    for p in UPLOAD_DIR.iterdir():
        if not p.is_file():
            continue

        loader_factory = LOADER_BY_EXT.get(p.suffix.lower())

        if loader_factory is None:
            skipped.append({"name": p.name, "reason": f"unsupported extension '{p.suffix}'"})
            continue

        try:
            loader = PyPDFLoader(str(p))
            docs = loader.load()

            print("DOC COUNT:", len(docs))

            documents.extend(docs)
            loaded.append({"name": p.name, "documents": len(docs)})
        except Exception as e:
            skipped.append({"name": p.name, "reason": f"{type(e).__name__}: {e}"})

    if not documents:
        raise HTTPException(
            status_code=400,
            detail={"error": "No documents could be loaded", "skipped": skipped},
        )

    for i, doc in enumerate(documents[:2]):
        print("PAGE", i)
        print("LEN:", len(doc.page_content))
        print(repr(doc.page_content[:200]))

    non_empty_documents = [
        doc for doc in documents
        if doc.page_content and doc.page_content.strip()
    ]

    if not non_empty_documents:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "Documents were loaded but no text could be extracted.",
                "loaded": loaded,
                "skipped": skipped,
            },
        )

    chunker = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    chunked_docs = chunker.split_documents(non_empty_documents)

    print("DOCUMENTS:", len(documents))
    print("NON EMPTY DOCUMENTS:", len(non_empty_documents))
    print("CHUNKS:", len(chunked_docs))

    if not chunked_docs:
        raise HTTPException(
            status_code=400,
            detail="No chunks were created from the documents."
        )

    QdrantVectorStore.from_documents(
        chunked_docs,
        embeddings,
        url=url,
        prefer_grpc=True,
        collection_name="sales_collection",
    )

    return {
        "status": "success",
        "loaded": loaded,
        "skipped": skipped,
        "documents": len(documents),
        "non_empty_documents": len(non_empty_documents),
        "chunks": len(chunked_docs),
    }

class ChatRequest(BaseModel):
    question: str
    thread_id: str = "default"

chat_memory = {}

def get_latest_csv_analysis():
    csv_files = list(UPLOAD_DIR.glob("*.csv"))

    if not csv_files:
        return "No CSV file has been uploaded yet."

    latest_csv = max(csv_files, key=lambda p: p.stat().st_mtime)

    df = pd.read_csv(latest_csv, encoding="latin1")

    analysis_parts = []

    total_sales = round(float(df["Sales"].sum()), 2)
    total_profit = round(float(df["Profit"].sum()), 2)
    total_orders = int(df["Order ID"].nunique())

    analysis_parts.append(f"""
GENERAL OVERVIEW:
Total sales: {total_sales}
Total profit: {total_profit}
Total orders: {total_orders}
""")

    if "Category" in df.columns:
        category_summary = df.groupby("Category").agg({
            "Sales": "sum",
            "Profit": "sum"
        }).sort_values(by="Profit", ascending=False)

        analysis_parts.append(f"""
CATEGORY ANALYSIS:
{category_summary.to_string()}

Best category by profit: {category_summary["Profit"].idxmax()}
Worst category by profit: {category_summary["Profit"].idxmin()}
""")

    if "Sub-Category" in df.columns:
        sub_category_summary = df.groupby("Sub-Category").agg({
            "Sales": "sum",
            "Profit": "sum"
        }).sort_values(by="Profit", ascending=True)

        analysis_parts.append(f"""
SUB-CATEGORY ANALYSIS:
{sub_category_summary.to_string()}

Most problematic sub-category by profit: {sub_category_summary["Profit"].idxmin()}
Best sub-category by profit: {sub_category_summary["Profit"].idxmax()}
""")

    if "Segment" in df.columns:
        segment_summary = df.groupby("Segment").agg({
            "Sales": "sum",
            "Profit": "sum"
        }).sort_values(by="Profit", ascending=False)

        analysis_parts.append(f"""
SEGMENT ANALYSIS:
{segment_summary.to_string()}

Best customer segment by profit: {segment_summary["Profit"].idxmax()}
""")

    if "Region" in df.columns:
        region_summary = df.groupby("Region").agg({
            "Sales": "sum",
            "Profit": "sum"
        }).sort_values(by="Profit", ascending=False)

        analysis_parts.append(f"""
REGION ANALYSIS:
{region_summary.to_string()}

Best region by profit: {region_summary["Profit"].idxmax()}
Worst region by profit: {region_summary["Profit"].idxmin()}
""")

    if "Discount" in df.columns and "Category" in df.columns:
        discount_summary = df.groupby("Category").agg({
            "Discount": "mean",
            "Profit": "sum"
        }).sort_values(by="Profit", ascending=True)

        analysis_parts.append(f"""
DISCOUNT ANALYSIS:
{discount_summary.to_string()}

Possible insight:
High discount levels may reduce profitability, especially in weak categories.
""")

    return "\n\n".join(analysis_parts)

@app.post("/chat")
async def chatbot(request: ChatRequest):
    vectorstore = QdrantVectorStore(
        client=client,
        collection_name="sales_collection",
        embedding=embeddings,
    )

    retriever = vectorstore.as_retriever(search_kwargs={"k": 4})
    docs = retriever.invoke(request.question)

    context = "\n\n".join([doc.page_content for doc in docs])

    csv_analysis_context = get_latest_csv_analysis()

    history = chat_memory.get(request.thread_id, [])

    history_text = "\n".join(
        [f"User: {item['question']}\nAssistant: {item['answer']}" for item in history[-5:]]
    )

    model = init_chat_model(
        "openai:google/gemini-2.5-flash-lite",
        temperature=0.1,
        timeout=30,
        max_tokens=500,
        api_key=os.getenv("OPENROUTER_API_KEY"),
        base_url="https://openrouter.ai/api/v1",
    )

    prompt = f"""
You are an AI-Powered Sales Analytics Assistant and a senior business analyst.

Your job is to help users understand the Superstore sales dataset.

Answer rules:
- Use Direct CSV Analysis with Pandas as the main source.
- Use the vector database context as supporting information.
- Do not say "not enough data" if Direct CSV Analysis contains relevant numbers.
- Always answer based on the uploaded CSV.
- Give clear business insights, not only numbers.
- When possible, mention sales, profit, category, segment, region or sub-category values.
- If the question is in Turkish, answer in Turkish.
- Keep the answer short and presentation-friendly.

Sales Data Context from Vector Database:
{context}

Direct CSV Analysis with Pandas:
{csv_analysis_context}

Conversation History:
{history_text}

Current Question:
{request.question}

Answer:
"""
    result = model.invoke(prompt)

    answer = result.content

    history.append({
        "question": request.question,
        "answer": answer
    })

    chat_memory[request.thread_id] = history

    return {
        "response": answer,
        "thread_id": request.thread_id,
        "memory_messages": len(history)
    }
    
