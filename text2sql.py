"""
text2sql.py  -  core logic (UI se alag, taaki test karna aasaan ho)

Flow:  question -> Gemini (schema ke saath) -> SQL -> safety check -> read-only DB par run -> DataFrame
"""
import os
import re
import sqlite3

import pandas as pd

DB_PATH = "sales.db"

# Gemini Flash model: free tier mein available hai.
# Agar "model not found" error aaye toh "gemini-2.5-flash" try karo.
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")

SYSTEM_PROMPT = """You are an expert SQLite data analyst.
Convert the user's question into ONE valid SQLite SELECT query.

Rules:
- Use ONLY the tables and columns present in the schema below.
- Return ONLY the SQL query. No explanation, no markdown, no comments.
- Only read data: SELECT (or WITH ... SELECT). Never modify data.
- Dates are stored as TEXT in 'YYYY-MM-DD' format; use strftime() for year/month.
- Add LIMIT 100 unless the question asks for an aggregate or a specific number of rows.
- If the question cannot be answered from the schema, return exactly: SELECT 'I cannot answer this from the available data' AS message;

Database schema:
{schema}
"""

# ---------- 1. Schema ----------
def get_schema(db_path: str = DB_PATH) -> str:
    """Tables + columns ko text mein nikalta hai (LLM ko yahi dikhate hain)."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    parts = []
    for (table,) in cur.fetchall():
        cols = cur.execute(f"PRAGMA table_info({table})").fetchall()
        col_text = ", ".join(f"{c[1]} {c[2]}" for c in cols)
        parts.append(f"{table}({col_text})")
    conn.close()
    return "\n".join(parts)


# ---------- 2. Gemini se SQL banwao ----------
def _clean_sql(text: str) -> str:
    """Agar model ne ```sql ... ``` laga diya ho toh hata do."""
    text = (text or "").strip()
    text = re.sub(r"^```(?:sql)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def generate_sql(question: str, schema: str, api_key: str, previous_error: str | None = None,
                 previous_sql: str | None = None) -> str:
    from google import genai  # yahan import taaki bina API ke baaki functions test ho sakein
    from google.genai import types

    client = genai.Client(api_key=api_key)

    user_msg = question
    if previous_error and previous_sql:
        user_msg = (
            f"Question: {question}\n\nYour previous SQL failed.\n"
            f"SQL: {previous_sql}\nError: {previous_error}\n"
            "Return a corrected SQL query only."
        )

    response = client.models.generate_content(
        model=MODEL,
        contents=user_msg,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT.format(schema=schema),
            temperature=0,
        ),
    )
    if not response.text:
        raise ValueError("Gemini ne koi jawab nahi diya. Sawaal dobara try karo.")
    return _clean_sql(response.text)


# ---------- 3. Safety (Chapter 8 se connect) ----------
BLOCKED = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|truncate|attach|detach|pragma|vacuum|reindex)\b",
    re.IGNORECASE,
)


def is_safe(sql: str) -> tuple[bool, str]:
    """Sirf single SELECT / WITH query allow karo."""
    s = sql.strip().rstrip(";").strip()
    if not s:
        return False, "Empty query."
    if ";" in s:
        return False, "Multiple statements allowed nahi hain."
    if not re.match(r"^(select|with)\b", s, re.IGNORECASE):
        return False, "Sirf SELECT queries allowed hain."
    bad = BLOCKED.search(s)
    if bad:
        return False, f"Blocked keyword mila: {bad.group(0).upper()}"
    return True, "OK"


# ---------- 4. Read-only DB par run ----------
def run_query(sql: str, db_path: str = DB_PATH) -> pd.DataFrame:
    # mode=ro  ->  database read-only khulta hai (double protection)
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


# ---------- 5. Poora pipeline (1 retry ke saath) ----------
def ask(question: str, api_key: str, db_path: str = DB_PATH):
    """Returns (sql, dataframe). Error aaye toh Exception raise hota hai."""
    schema = get_schema(db_path)
    sql = generate_sql(question, schema, api_key)

    ok, msg = is_safe(sql)
    if not ok:
        raise ValueError(f"Query block ho gayi: {msg}\nGenerated SQL: {sql}")

    try:
        return sql, run_query(sql, db_path)
    except Exception as first_error:
        # ek baar Gemini ko error dikhake retry
        sql2 = generate_sql(question, schema, api_key, previous_error=str(first_error), previous_sql=sql)
        ok, msg = is_safe(sql2)
        if not ok:
            raise ValueError(f"Query block ho gayi: {msg}\nGenerated SQL: {sql2}")
        return sql2, run_query(sql2, db_path)
