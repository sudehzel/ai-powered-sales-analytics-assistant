# 📊 AI-Powered Sales Analytics Assistant

An end-to-end AI-powered analytics platform that transforms sales datasets into actionable business insights using RAG, Vector Databases, and Large Language Models.

## 🚀 Project Highlights

- CSV-based sales analytics
- KPI dashboard
- Interactive visualizations
- AI-powered business recommendations
- RAG architecture
- Qdrant Vector Database
- Gemini LLM integration
- Dockerized deployment



📊 AI-Powered Sales Analytics Assistant

Project Overview

AI-Powered Sales Analytics Assistant is an end-to-end analytics application that allows users to upload sales datasets, generate business insights, visualize KPIs, and interact with their data using natural language.

Unlike traditional dashboards, this project combines data analytics, vector databases, retrieval-augmented generation (RAG), and large language models (LLMs) to provide AI-powered business recommendations.

⸻

Features

* Upload sales datasets in CSV format
* Automatic KPI generation
* Sales and profit analysis
* Interactive business visualizations
* AI-powered chatbot for natural language queries
* Short-term conversation memory
* Vector-based retrieval with Qdrant
* Retrieval-Augmented Generation (RAG) workflow
* Dockerized architecture

⸻

Tech Stack

Backend

* FastAPI
* Pandas
* LangChain

Frontend

* Streamlit

AI & RAG

* OpenRouter
* Gemini 2.5 Flash Lite
* OpenAI Embeddings
* Qdrant Vector Database

Infrastructure

* Docker
* Docker Compose

⸻

System Architecture

User → Streamlit UI → FastAPI Backend → Data Analysis (Pandas)

↓

Business Summaries

↓

Embeddings

↓

Qdrant Vector Database

↓

Retriever

↓

LLM (Gemini)

↓

AI Business Insights

⸻

How It Works

Step 1: Upload Dataset

The user uploads a sales dataset through the Streamlit interface.

Step 2: Data Analysis

The backend analyzes:

* Total Sales
* Total Profit
* Total Orders
* Category Performance
* Regional Performance
* Customer Segment Performance
* Discount Analysis

Step 3: Business Knowledge Generation

The analytical results are converted into structured business summaries.

Step 4: Vectorization

Business summaries are:

* Chunked
* Embedded
* Stored in Qdrant Vector Database

Step 5: AI-Powered Question Answering

When a user asks a question:

1. Relevant business context is retrieved from Qdrant.
2. Retrieved context is combined with conversation history.
3. Gemini generates a business-focused response.
4. The answer is displayed in the chatbot interface.

⸻

Dashboard Features

KPI Cards

* Total Sales
* Total Profit
* Total Orders

Business Insights

* Most profitable category
* Least profitable category
* Best performing region

Visualizations

* Profit by Category
* Sales by Region
* Profit by Segment

⸻

Example Questions

* Which category generates the highest profit?
* Which region has the highest sales?
* What is the most profitable customer segment?
* Why is Furniture underperforming?
* How can sales performance be improved?

⸻

Future Improvements

* Authentication and user management
* Advanced dashboard filtering
* Multi-dataset support
* Source citation for AI responses
* Persistent chat history
* Forecasting and predictive analytics

⸻

Learning Outcomes

Through this project I gained hands-on experience with:

* FastAPI development
* Streamlit applications
* Docker containerization
* Vector databases
* Retrieval-Augmented Generation (RAG)
* Embedding models
* Large Language Model integration
* Business analytics workflows

⸻

Author

Sude Hızel

AI-Powered Sales Analytics Assistant Project