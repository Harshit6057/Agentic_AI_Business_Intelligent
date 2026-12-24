"""
BizIntel AI — Text-to-SQL Generator
Uses the LLM to generate SQL from a natural-language question,
then validates it through sql_guard before returning.

Schema context is injected as a compact, pre-approved excerpt.
Only analytics.* and ecommerce/pharma/synthetic views are exposed.
The read-only DB role (bizintel_readonly) is used for execution.

When PostgreSQL is not available, the module falls back to returning
the generated SQL for inspection without executing it.
"""

from __future__ import annotations
import re
import textwrap
from typing import Optional

from rag.sql_guard import validate, SQLGuardError, is_safe
from rag.llm_client import get_llm_client, LLMUnavailableError


# ─── Schema context (compact — not full DDL) ──────────────────────────────────

SCHEMA_CONTEXT = textwrap.dedent("""
Available views and tables (read-only):

analytics.fact_order_items
  Grain: one row per delivered order item (ecommerce)
  Columns: order_id, order_item_id, product_id, seller_id, customer_unique_id,
           order_date DATE, order_month DATE, order_year SMALLINT, order_month_num SMALLINT,
           category_en TEXT, customer_state TEXT, seller_state TEXT,
           item_price_brl NUMERIC, freight_value_brl NUMERIC, total_gmv_brl NUMERIC,
           delivery_delay_days INT, is_on_time BOOL,
           simulated_unit_cost_brl NUMERIC [SIMULATED],
           simulated_gross_profit_brl NUMERIC [SIMULATED],
           simulated_gross_margin_pct NUMERIC [SIMULATED],
           simulated_discount_pct NUMERIC [SIMULATED]

analytics.v_olist_monthly_kpis
  Columns: order_month DATE, order_year, order_month_num,
           order_count INT, total_gmv_brl NUMERIC, aov_brl NUMERIC,
           on_time_rate_pct NUMERIC,
           sim_gross_profit_brl NUMERIC [SIMULATED], sim_gross_margin_pct NUMERIC [SIMULATED]

analytics.v_olist_category_kpis
  Columns: category_en TEXT, order_count INT, item_count INT,
           unique_products INT, total_gmv_brl NUMERIC, avg_item_price_brl NUMERIC,
           pct_of_total_gmv NUMERIC, sim_gross_profit_brl NUMERIC [SIMULATED]

analytics.fact_pharma_sales
  Grain: one row per month per ATC code (pharma)
  Columns: sale_month DATE, sale_year SMALLINT, sale_month_num SMALLINT,
           atc_code TEXT, atc_name TEXT, quantity_sold_units NUMERIC,
           simulated_revenue_eur NUMERIC [SIMULATED],
           simulated_gross_profit_eur NUMERIC [SIMULATED],
           simulated_margin_pct NUMERIC [SIMULATED],
           simulated_volume_target NUMERIC [SIMULATED]

analytics.v_pharma_monthly_kpis
  Columns: sale_month DATE, sale_year, sale_month_num, atc_code,
           total_units_sold NUMERIC, sim_total_revenue_eur NUMERIC [SIMULATED],
           sim_gross_margin_pct NUMERIC [SIMULATED]

ecommerce.order_reviews
  Columns: review_id, order_id, review_score SMALLINT(1-5),
           review_comment_message TEXT, review_creation_date TIMESTAMP

synthetic.inventory_snapshots
  Columns: product_id, snapshot_date DATE, closing_stock NUMERIC,
           reorder_point NUMERIC, inventory_value_brl NUMERIC [SIMULATED]

synthetic.pharma_inventory
  Columns: atc_code, inventory_date DATE, closing_stock NUMERIC,
           reorder_point NUMERIC, simulated_expiry_waste NUMERIC [SIMULATED]

[SIMULATED] = derived from synthetic cost/price data, not actual business records.
""").strip()


SQL_SYSTEM_PROMPT = textwrap.dedent("""
You are a PostgreSQL query generator for a business intelligence platform.
You have READ-ONLY access to the following tables:

{schema}

Rules you MUST follow:
1. Output ONLY valid SQL — no explanation, no markdown code fences, no comments.
2. Use only SELECT statements. Never INSERT, UPDATE, DELETE, DROP, CREATE, or TRUNCATE.
3. Add LIMIT 100 unless a smaller limit is specified.
4. Use only the tables and columns listed above.
5. Columns marked [SIMULATED] contain synthetic data — include a note if you use them.
6. If the question cannot be answered with available columns, output exactly:
   INSUFFICIENT_DATA: <brief reason>
7. Use schema-qualified names, e.g. analytics.fact_order_items.
""").format(schema=SCHEMA_CONTEXT)


# ─── Generator ────────────────────────────────────────────────────────────────

class TextToSQL:
    """Generate, validate, and optionally execute SQL from a natural-language question."""

    def __init__(self, db_url: Optional[str] = None):
        """
        db_url: SQLAlchemy connection string for a read-only PostgreSQL role.
        If None, SQL is returned but not executed.
        """
        self._db_url = db_url
        self._engine = None

    def _get_engine(self):
        if self._engine is not None:
            return self._engine
        if not self._db_url:
            return None
        from sqlalchemy import create_engine
        self._engine = create_engine(self._db_url)
        return self._engine

    def generate(self, question: str) -> dict:
        """
        Generate SQL from a question.
        Returns:
            {
              "sql": str | None,
              "safe": bool,
              "safety_error": str | None,
              "insufficient_data": bool,
              "reason": str | None,  # if insufficient_data
              "raw_llm_output": str,
            }
        """
        llm = get_llm_client()
        try:
            raw = llm.invoke_with_system(SQL_SYSTEM_PROMPT, question)
        except LLMUnavailableError as e:
            return {"sql": None, "safe": False,
                    "safety_error": str(e), "raw_llm_output": "",
                    "insufficient_data": False}

        raw = raw.strip()
        # Strip markdown fences if LLM adds them despite instructions
        raw = re.sub(r"^```sql\s*", "", raw, flags=re.IGNORECASE)
        raw = re.sub(r"```\s*$",   "", raw)
        raw = raw.strip()

        if raw.upper().startswith("INSUFFICIENT_DATA"):
            reason = raw.split(":", 1)[1].strip() if ":" in raw else raw
            return {"sql": None, "safe": True,
                    "insufficient_data": True, "reason": reason,
                    "raw_llm_output": raw}

        safe, result = is_safe(raw)
        return {
            "sql":               result if safe else None,
            "safe":              safe,
            "safety_error":      None if safe else result,
            "insufficient_data": False,
            "raw_llm_output":    raw,
        }

    def execute(self, sql: str, timeout_ms: int = 10_000) -> dict:
        """
        Execute a validated SQL query.
        Returns {"rows": list[dict], "columns": list[str], "row_count": int}
        or {"error": str}.
        """
        engine = self._get_engine()
        if engine is None:
            return {"error": "No database connection configured."}
        from sqlalchemy import text, event
        try:
            with engine.connect() as conn:
                # Set statement timeout for PostgreSQL
                conn.execute(text(f"SET statement_timeout = {timeout_ms}"))
                result = conn.execute(text(sql))
                cols   = list(result.keys())
                rows   = [dict(zip(cols, row)) for row in result.fetchall()]
            return {"rows": rows, "columns": cols, "row_count": len(rows)}
        except Exception as e:
            return {"error": str(e)[:300]}

    def answer(self, question: str) -> dict:
        """
        Full pipeline: generate SQL → validate → execute (if DB available).
        """
        gen = self.generate(question)
        if gen.get("insufficient_data"):
            return {
                "question":           question,
                "status":             "insufficient_data",
                "reason":             gen.get("reason"),
                "sql":                None,
                "data":               None,
            }
        if not gen["safe"]:
            return {
                "question":    question,
                "status":      "blocked",
                "safety_error": gen.get("safety_error"),
                "sql":         None,
                "data":        None,
            }

        sql = gen["sql"]
        engine = self._get_engine()
        if engine is None:
            return {
                "question": question,
                "status":   "sql_generated_no_db",
                "sql":      sql,
                "data":     None,
                "note":     "PostgreSQL not configured. SQL validated but not executed.",
            }

        data = self.execute(sql)
        return {
            "question": question,
            "status":   "success" if "error" not in data else "db_error",
            "sql":      sql,
            "data":     data,
        }


# ─── Schema description for prompt injection ──────────────────────────────────

def get_schema_context() -> str:
    return SCHEMA_CONTEXT
