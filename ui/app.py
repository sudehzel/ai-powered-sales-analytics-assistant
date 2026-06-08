import streamlit as st
import requests
import pandas as pd

API_URL = "http://api:8000"

st.set_page_config(
    page_title="AI Sales Assistant",
    page_icon="📊",
    layout="centered"
)

st.title("📊 AI-Powered Sales Analytics Assistant")
st.write("Upload your Superstore CSV dataset and ask questions about your sales data.")

# CSV Upload
uploaded_file = st.file_uploader(
    "Choose a CSV file",
    type=["csv"]
)

if uploaded_file is not None:

    if st.button("Upload CSV"):

        files = {
            "file": (
                uploaded_file.name,
                uploaded_file.getvalue(),
                "text/csv"
            )
        }

        response = requests.post(
            f"{API_URL}/upload_csv",
            files=files
        )

        if response.status_code == 200:
            st.success("CSV uploaded and analyzed successfully!")
            result = response.json()

            st.subheader("Dataset Summary")

            col1, col2, col3 = st.columns(3)
            col1.metric("Total Sales", result["total_sales"])
            col2.metric("Total Profit", result["total_profit"])
            col3.metric("Total Orders", result["total_orders"])

            st.write("Best Category by Profit:", result["best_category_by_profit"])
            st.write("Worst Category by Profit:", result["worst_category_by_profit"])
            st.write("Best Region by Sales:", result["best_region_by_sales"])

            st.subheader("💡 Key Business Insights")

            st.info(
                f"""
                - {result["best_category_by_profit"]} is the most profitable category.
                - {result["worst_category_by_profit"]} is the weakest category by profit.
                - {result["best_region_by_sales"]} is the strongest region by sales.
                - Low-profit categories should be reviewed for pricing, discount, and marketing strategy.
                """
            )

            with st.expander("Raw API Response"):
                st.json(result)

            uploaded_file.seek(0)
            df = pd.read_csv(uploaded_file, encoding="latin1")

            st.subheader("📊 Sales Visualizations")

            category_profit = df.groupby("Category")["Profit"].sum().sort_values(ascending=False)
            region_sales = df.groupby("Region")["Sales"].sum().sort_values(ascending=False)
            segment_profit = df.groupby("Segment")["Profit"].sum().sort_values(ascending=False)

            st.write("Profit by Category")
            st.bar_chart(category_profit)

            st.write("Sales by Region")
            st.bar_chart(region_sales)

            st.write("Profit by Segment")
            st.bar_chart(segment_profit)


        else:
            st.error(f"Upload failed: {response.status_code}")
            st.write(response.text)

st.divider()

st.subheader("💬 Chat with your Sales Assistant")

st.markdown("**Try these demo questions:**")

demo_questions = [
    "Toplam satış ve toplam kar nedir?",
    "En karlı kategori hangisi?",
    "En düşük karlı kategori hangisi?",
    "En karlı müşteri segmenti hangisi?",
    "En yüksek satış hangi bölgede?",
    "Furniture kategorisinde sorun ne olabilir?",
    "En problemli alt kategori hangisi?",
    "Verilere göre yönetime 3 öneri ver.",
    "Satışları artırmak için ne önerirsin?",
    "Peki bunu nasıl düzeltebiliriz?"
]

selected_demo_question = st.selectbox(
    "Choose a demo question",
    [""] + demo_questions
)

if "messages" not in st.session_state:
    st.session_state.messages = []

if st.button("Clear Chat"):
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

question = st.chat_input("Ask a question about your sales data")

if selected_demo_question:
    question = selected_demo_question

if question:
    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.write(question)

    payload = {
        "question": question,
        "thread_id": "streamlit_session"
    }

    response = requests.post(
        f"{API_URL}/chat",
        json=payload
    )

    if response.status_code == 200:
        answer = response.json()["response"]

        st.session_state.messages.append({
            "role": "assistant",
            "content": answer
        })

        with st.chat_message("assistant"):
            st.write(answer)

    else:
        st.error("Something went wrong.")
        st.write(response.text)