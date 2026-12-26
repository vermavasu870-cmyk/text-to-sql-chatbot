# Text-to-SQL Chatbot (Gemini + SQLite + Streamlit)

## Setup
```
pip install -r requirements.txt
python create_db.py          # sales.db banata hai
set GEMINI_API_KEY=your_key      (Windows)   |   export GEMINI_API_KEY=your_key   (Mac/Linux)
streamlit run app.py
```
API key sidebar mein bhi daal sakte ho.

## Files
- create_db.py  : sample database (customers, products, orders)
- text2sql.py   : core logic (schema, Gemini call, safety check, read-only run, retry)
- app.py        : Streamlit UI
