"""
app.py  -  Streamlit UI
Run:  streamlit run app.py
"""
import os

import pandas as pd
import streamlit as st

from text2sql import MODEL, ask, get_schema

st.set_page_config(page_title="Text-to-SQL Chatbot", page_icon="🗄️", layout="wide")
st.title("🗄️ Text-to-SQL Chatbot")
st.caption("Apna sawaal English mein poochho. Gemini SQL banayega aur database par chalayega.")

# ---------- Sidebar ----------
with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "Gemini API Key",
        type="password",
        value=os.getenv("GEMINI_API_KEY", ""),
        help="aistudio.google.com se free mein banao",
    )
    st.write(f"**Model:** `{MODEL}`")
    st.subheader("Database schema")
    if os.path.exists("sales.db"):
        st.code(get_schema(), language="sql")
    else:
        st.error("sales.db nahi mila. Pehle `python create_db.py` chalao.")

    st.subheader("Example sawaal")
    examples = [
        "Top 5 customers by total spending?",
        "Which month had the highest sales?",
        "How many orders were placed in 2024?",
        "Total revenue by product category",
        "Which city has the most customers?",
        "Average order amount per year",
    ]
    for ex in examples:
        if st.button(ex, use_container_width=True):
            st.session_state["question"] = ex

# ---------- Main ----------
question = st.text_input("Tumhara sawaal:", key="question", placeholder="e.g. Top 5 products by revenue")

if st.button("Run", type="primary"):
    if not api_key:
        st.warning("Sidebar mein API key daalo.")
    elif not question.strip():
        st.warning("Pehle sawaal likho.")
    else:
        with st.spinner("Gemini SQL bana raha hai..."):
            try:
                sql, df = ask(question, api_key)
            except Exception as e:
                st.error(str(e))
            else:
                st.subheader("Generated SQL")
                st.code(sql, language="sql")

                st.subheader(f"Result ({len(df)} rows)")
                st.dataframe(df, use_container_width=True)

                # 2 columns aur doosra numeric ho toh bar chart bhi dikhao
                if len(df.columns) == 2 and pd.api.types.is_numeric_dtype(df.iloc[:, 1]) and len(df) > 1:
                    st.bar_chart(df.set_index(df.columns[0]))
