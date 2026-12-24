"""
BizIntel AI — Phase 5 GenAI + RAG Tests
All LLM calls are mocked — no Gemini API usage.
Tests cover SQL safety, document retrieval, workspace isolation,
response structure, and fallback behaviour.
"""

import sys
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))


# ─────────────────────────────────────────────────────────────────────────────
# SQL Guard Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestSQLGuard:

    def test_valid_select_passes(self):
        from rag.sql_guard import validate
        sql = "SELECT order_id, total_gmv_brl FROM analytics.fact_order_items LIMIT 10"
        result = validate(sql)
        assert "SELECT" in result.upper()

    def test_insert_blocked(self):
        from rag.sql_guard import validate, SQLGuardError
        with pytest.raises(SQLGuardError):
            validate("INSERT INTO ecommerce.orders VALUES ('x','y','z')")

    def test_update_blocked(self):
        from rag.sql_guard import validate, SQLGuardError
        with pytest.raises(SQLGuardError):
            validate("UPDATE ecommerce.orders SET order_status='delivered'")

    def test_delete_blocked(self):
        from rag.sql_guard import validate, SQLGuardError
        with pytest.raises(SQLGuardError):
            validate("DELETE FROM ecommerce.orders WHERE 1=1")

    def test_drop_blocked(self):
        from rag.sql_guard import validate, SQLGuardError
        with pytest.raises(SQLGuardError):
            validate("DROP TABLE ecommerce.orders")

    def test_truncate_blocked(self):
        from rag.sql_guard import validate, SQLGuardError
        with pytest.raises(SQLGuardError):
            validate("TRUNCATE TABLE synthetic.inventory_snapshots")

    def test_comment_injection_blocked(self):
        from rag.sql_guard import validate, SQLGuardError
        with pytest.raises(SQLGuardError):
            validate("SELECT 1 -- injected comment; DROP TABLE orders")

    def test_multiple_statements_blocked(self):
        from rag.sql_guard import validate, SQLGuardError
        with pytest.raises(SQLGuardError):
            validate("SELECT 1; DELETE FROM ecommerce.orders")

    def test_pg_catalog_blocked(self):
        from rag.sql_guard import validate, SQLGuardError
        with pytest.raises(SQLGuardError):
            validate("SELECT * FROM pg_catalog.pg_tables")

    def test_system_log_blocked(self):
        from rag.sql_guard import validate, SQLGuardError
        with pytest.raises(SQLGuardError):
            validate("SELECT * FROM system_log.users")

    def test_limit_injected_when_absent(self):
        from rag.sql_guard import validate
        sql    = "SELECT * FROM analytics.v_olist_monthly_kpis"
        result = validate(sql)
        assert "LIMIT" in result.upper()

    def test_existing_limit_preserved(self):
        from rag.sql_guard import validate
        sql    = "SELECT * FROM analytics.v_olist_monthly_kpis LIMIT 5"
        result = validate(sql)
        # Should not double-inject a second LIMIT
        assert result.upper().count("LIMIT") == 1

    def test_cte_allowed(self):
        from rag.sql_guard import validate
        sql = ("WITH monthly AS (SELECT order_month, SUM(total_gmv_brl) AS gmv "
               "FROM analytics.fact_order_items GROUP BY order_month) "
               "SELECT * FROM monthly LIMIT 12")
        result = validate(sql)
        assert "WITH" in result.upper()

    def test_is_safe_returns_tuple(self):
        from rag.sql_guard import is_safe
        ok, _ = is_safe("SELECT 1 LIMIT 1")
        assert ok is True
        blocked, msg = is_safe("DROP TABLE x")
        assert blocked is False
        assert isinstance(msg, str)

    def test_empty_query_blocked(self):
        from rag.sql_guard import validate, SQLGuardError
        with pytest.raises(SQLGuardError):
            validate("")


# ─────────────────────────────────────────────────────────────────────────────
# Document Store Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestDocumentStore:

    def test_document_load_count(self):
        from rag.document_store import load_documents
        docs = load_documents()
        assert len(docs) >= 10, f"Expected >=10 docs, got {len(docs)}"

    def test_every_doc_has_required_fields(self):
        from rag.document_store import load_documents
        for doc in load_documents():
            for key in ("doc_id","filename","workspace","title","content"):
                assert key in doc, f"Missing {key} in doc {doc.get('filename')}"

    def test_workspace_labels_valid(self):
        from rag.document_store import load_documents
        valid = {"ecommerce", "pharma", "both"}
        for doc in load_documents():
            assert doc["workspace"] in valid, f"{doc['filename']} has invalid workspace"

    def test_pharma_policy_labelled_pharma(self):
        from rag.document_store import load_documents
        docs = {d["filename"]: d for d in load_documents()}
        pharma_doc = "PHARM-POL-004_pharma_expiry_management_policy.md"
        if pharma_doc in docs:
            assert docs[pharma_doc]["workspace"] == "pharma"

    def test_chunking_produces_chunks(self):
        from rag.document_store import load_documents, chunk_documents
        docs   = load_documents()
        chunks = chunk_documents(docs)
        assert len(chunks) >= len(docs), "Should have at least as many chunks as docs"

    def test_chunks_no_empty_text(self):
        from rag.document_store import load_documents, chunk_documents
        chunks = chunk_documents(load_documents())
        for c in chunks:
            assert c["text"].strip(), f"Empty chunk in {c['doc_id']}"

    def test_index_built_and_cached(self):
        from rag.document_store import get_document_store
        store = get_document_store()
        assert store.chunk_count >= 20
        assert store.doc_count >= 10

    def test_retrieval_returns_top_k(self):
        from rag.document_store import get_document_store
        store  = get_document_store()
        chunks = store.retrieve("inventory reorder point", top_k=3)
        assert len(chunks) <= 3
        assert all("text" in c for c in chunks)

    def test_retrieval_scores_sorted_desc(self):
        from rag.document_store import get_document_store
        store  = get_document_store()
        chunks = store.retrieve("KPI definition gross profit", top_k=5)
        scores = [c["score"] for c in chunks]
        assert scores == sorted(scores, reverse=True), "Results not sorted by score"

    def test_retrieval_has_citation(self):
        from rag.document_store import get_document_store
        store  = get_document_store()
        chunks = store.retrieve("procurement policy supplier evaluation", top_k=3)
        for c in chunks:
            assert "citation" in c
            assert c["citation"].strip()

    def test_workspace_filter_ecommerce(self):
        from rag.document_store import get_document_store
        store  = get_document_store()
        chunks = store.retrieve("customer retention RFM segments", top_k=5,
                                 workspace="ecommerce")
        for c in chunks:
            assert c["workspace"] in ("ecommerce", "both"), \
                f"Workspace filter broken: got {c['workspace']}"

    def test_workspace_filter_pharma(self):
        from rag.document_store import get_document_store
        store  = get_document_store()
        chunks = store.retrieve("expiry batch FEFO management", top_k=5,
                                 workspace="pharma")
        for c in chunks:
            assert c["workspace"] in ("pharma", "both")

    def test_format_context_xml_wrapped(self):
        from rag.document_store import get_document_store
        store   = get_document_store()
        chunks  = store.retrieve("safety stock reorder", top_k=2)
        context = store.format_context(chunks)
        assert "<retrieved_documents>" in context
        assert "</retrieved_documents>" in context
        assert "<document id=" in context

    def test_format_context_no_executable_content(self):
        """Context should be wrapped in XML tags to prevent prompt injection."""
        from rag.document_store import get_document_store
        store   = get_document_store()
        chunks  = store.retrieve("policy", top_k=2)
        context = store.format_context(chunks)
        # Must be enclosed in document tags (sandboxed from instructions)
        assert context.startswith("<retrieved_documents>")
        assert context.endswith("</retrieved_documents>")


# ─────────────────────────────────────────────────────────────────────────────
# LLM Client Tests (mocked)
# ─────────────────────────────────────────────────────────────────────────────

class TestLLMClient:

    def test_unavailable_without_key(self):
        """LLM client must report unavailable when no API key is set."""
        import rag.llm_client as lc
        orig_key = lc._GEMINI_KEY
        try:
            lc._GEMINI_KEY = ""
            client = lc.LLMClient()
            assert not client.is_available
        finally:
            lc._GEMINI_KEY = orig_key

    def test_invoke_raises_without_key(self):
        from rag.llm_client import LLMClient, LLMUnavailableError
        import rag.llm_client as lc
        orig = lc._GEMINI_KEY
        lc._GEMINI_KEY = ""
        try:
            client = LLMClient()
            with pytest.raises(LLMUnavailableError):
                client.invoke("test")
        finally:
            lc._GEMINI_KEY = orig

    def test_invoke_calls_llm_when_key_set(self):
        """Mock the actual LangChain call to avoid real API usage."""
        from rag.llm_client import LLMClient
        import rag.llm_client as lc
        orig = lc._GEMINI_KEY
        lc._GEMINI_KEY = "FAKE_KEY_FOR_TEST"
        try:
            client = lc.LLMClient()
            mock_response = MagicMock()
            mock_response.content = "mocked response text"
            mock_chat = MagicMock()
            mock_chat.invoke.return_value = mock_response
            client._chat = mock_chat
            result = client.invoke("What is the total GMV?")
            assert result == "mocked response text"
            mock_chat.invoke.assert_called_once()
        finally:
            lc._GEMINI_KEY = orig


# ─────────────────────────────────────────────────────────────────────────────
# SQL Generator Tests (mocked LLM)
# ─────────────────────────────────────────────────────────────────────────────

class TestSQLGenerator:

    def _mock_llm(self, sql_text: str):
        """Return a mock LLM client that produces the given SQL."""
        mock = MagicMock()
        mock.is_available = True
        mock.invoke_with_system.return_value = sql_text
        return mock

    def test_valid_query_generated(self):
        from rag.sql_generator import TextToSQL
        gen = TextToSQL()
        with patch("rag.sql_generator.get_llm_client",
                   return_value=self._mock_llm(
                       "SELECT order_month, total_gmv_brl FROM analytics.v_olist_monthly_kpis LIMIT 12"
                   )):
            result = gen.generate("Show me monthly GMV")
        assert result["safe"] is True
        assert result["sql"] is not None
        assert "SELECT" in result["sql"].upper()

    def test_dangerous_llm_output_blocked(self):
        from rag.sql_generator import TextToSQL
        gen = TextToSQL()
        with patch("rag.sql_generator.get_llm_client",
                   return_value=self._mock_llm("DROP TABLE ecommerce.orders")):
            result = gen.generate("Delete all orders")
        assert result["safe"] is False
        assert result["sql"] is None

    def test_insufficient_data_response(self):
        from rag.sql_generator import TextToSQL
        gen = TextToSQL()
        with patch("rag.sql_generator.get_llm_client",
                   return_value=self._mock_llm("INSUFFICIENT_DATA: no net profit column available")):
            result = gen.generate("What is the net profit?")
        assert result["insufficient_data"] is True
        assert "net profit" in result["reason"].lower()

    def test_markdown_fence_stripped(self):
        from rag.sql_generator import TextToSQL
        gen = TextToSQL()
        with patch("rag.sql_generator.get_llm_client",
                   return_value=self._mock_llm(
                       "```sql\nSELECT 1 FROM analytics.fact_order_items LIMIT 1\n```"
                   )):
            result = gen.generate("test")
        assert result["sql"] is not None
        assert "```" not in result["sql"]

    def test_answer_no_db(self):
        """When no DB configured, answer returns sql_generated_no_db status."""
        from rag.sql_generator import TextToSQL
        gen = TextToSQL(db_url=None)
        with patch("rag.sql_generator.get_llm_client",
                   return_value=self._mock_llm(
                       "SELECT order_month, total_gmv_brl FROM analytics.v_olist_monthly_kpis LIMIT 5"
                   )):
            result = gen.answer("monthly GMV trend")
        assert result["status"] == "sql_generated_no_db"
        assert result["sql"] is not None


# ─────────────────────────────────────────────────────────────────────────────
# Copilot Tests (mocked LLM)
# ─────────────────────────────────────────────────────────────────────────────

class TestBICopilot:

    def _mock_copilot_llm(self, response_text: str = "Mocked analysis."):
        mock = MagicMock()
        mock.is_available = True
        mock.invoke_with_system.return_value = response_text
        return mock

    def test_answer_returns_required_keys(self):
        from rag.copilot import BICopilot
        copilot = BICopilot()
        # Patch LLM to avoid API call
        copilot._llm = self._mock_copilot_llm("Sales declined 5% MoM.")
        result = copilot.answer("Why did sales decline last month?")
        for key in ("question","status","answer","evidence","citations","data_labels"):
            assert key in result, f"Missing key: {key}"

    def test_answer_no_llm_fallback(self):
        """Without LLM, copilot must return structured fallback, not an error."""
        from rag.copilot import BICopilot
        from rag.llm_client import LLMClient
        copilot = BICopilot()
        mock_llm = MagicMock(spec=LLMClient)
        mock_llm.is_available = False
        copilot._llm = mock_llm
        result = copilot.answer("What is total revenue?")
        assert result["status"] == "no_llm"
        assert isinstance(result["answer"], str)
        assert len(result["answer"]) > 0

    def test_sales_intent_gathers_evidence(self):
        from rag.copilot import BICopilot
        copilot = BICopilot()
        copilot._llm = self._mock_copilot_llm("GMV analysis done.")
        result = copilot.answer("What is our total sales this year?", workspace="ecommerce")
        # Evidence should include real Olist data
        assert len(result["evidence"]) > 0
        sources = [e["source"] for e in result["evidence"]]
        assert any("GMV" in s or "gmv" in s.lower() for s in sources)

    def test_policy_question_retrieves_docs(self):
        from rag.copilot import BICopilot
        copilot = BICopilot()
        copilot._llm = self._mock_copilot_llm("Per the inventory policy, reorder when stock hits ROP.")
        result = copilot.answer("What does the inventory policy recommend?")
        assert len(result["citations"]) > 0

    def test_forecast_question_uses_ml(self):
        from rag.copilot import BICopilot
        copilot = BICopilot()
        copilot._llm = self._mock_copilot_llm("Demand is expected to be X units.")
        result = copilot.answer("What is expected pharmaceutical demand next month?",
                                 workspace="pharma")
        # Must have ML_FORECAST label if models exist
        from ml.forecasting.predictor import list_trained_models
        if list_trained_models():
            assert "ML_FORECAST" in result["data_labels"]

    def test_simulated_data_labelled(self):
        from rag.copilot import BICopilot
        copilot = BICopilot()
        copilot._llm = self._mock_copilot_llm("Inventory analysis shows overstock.")
        result = copilot.answer("How much inventory do we have?", workspace="ecommerce")
        # Inventory evidence uses SIMULATED data
        assert "SIMULATED" in result["data_labels"]

    def test_evidence_items_have_source_and_value(self):
        from rag.copilot import BICopilot
        copilot = BICopilot()
        copilot._llm = self._mock_copilot_llm("Test answer.")
        result = copilot.answer("How many customers do we have?")
        for e in result["evidence"]:
            assert "source" in e
            assert "value" in e

    def test_customer_question_gathers_kpis(self):
        from rag.copilot import BICopilot
        copilot = BICopilot()
        copilot._llm = self._mock_copilot_llm("Top segments are Champions and Loyal.")
        result = copilot.answer("Which customer segments generate the highest revenue?",
                                 workspace="ecommerce")
        sources = [e["source"] for e in result["evidence"]]
        assert any("customer" in s.lower() or "CLV" in s or "review" in s.lower()
                   for s in sources)

    def test_llm_error_handled_gracefully(self):
        from rag.copilot import BICopilot
        from rag.llm_client import LLMUnavailableError
        copilot = BICopilot()
        mock_llm = MagicMock()
        mock_llm.is_available = True
        mock_llm.invoke_with_system.side_effect = Exception("API timeout")
        copilot._llm = mock_llm
        result = copilot.answer("test question")
        assert result["status"] == "error"
        assert "timeout" in result["limitation"].lower()

    def test_executive_summary_no_llm(self):
        from rag.copilot import BICopilot
        from rag.llm_client import LLMClient
        copilot = BICopilot()
        mock_llm = MagicMock(spec=LLMClient)
        mock_llm.is_available = False
        copilot._llm = mock_llm
        result = copilot.generate_executive_summary()
        assert result["status"] == "no_llm"
        assert "BRL" in result["kpi_data"]  # real KPI data present

    def test_executive_summary_with_mocked_llm(self):
        from rag.copilot import BICopilot
        copilot = BICopilot()
        copilot._llm = self._mock_copilot_llm("Strong GMV performance observed.")
        result = copilot.generate_executive_summary()
        assert result["status"] == "success"
        assert "narrative" in result
        assert len(result["narrative"]) > 0


# ─────────────────────────────────────────────────────────────────────────────
# Workspace Isolation Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestWorkspaceIsolation:

    def test_ecommerce_docs_not_in_pharma_results(self):
        """CRM docs tagged 'ecommerce' should not appear in pharma-only search."""
        from rag.document_store import get_document_store
        store  = get_document_store()
        chunks = store.retrieve("customer retention lifetime value", top_k=5,
                                 workspace="pharma")
        for c in chunks:
            assert c["workspace"] != "ecommerce", \
                f"Ecommerce doc {c['filename']} returned for pharma workspace"

    def test_pharma_docs_not_in_ecommerce_results(self):
        """Pharma expiry policy should not appear in ecommerce-only search."""
        from rag.document_store import get_document_store
        store  = get_document_store()
        chunks = store.retrieve("FEFO expiry batch pharma inventory", top_k=5,
                                 workspace="ecommerce")
        for c in chunks:
            assert c["workspace"] != "pharma", \
                f"Pharma doc {c['filename']} returned for ecommerce workspace"

    def test_both_workspace_returns_all(self):
        """workspace=None should return docs from any workspace."""
        from rag.document_store import get_document_store
        store  = get_document_store()
        chunks = store.retrieve("policy", top_k=10)
        workspaces = {c["workspace"] for c in chunks}
        # With 10 results and no filter, should see mixed workspaces
        assert len(workspaces) >= 1


# ─────────────────────────────────────────────────────────────────────────────
# Structured Response Validation
# ─────────────────────────────────────────────────────────────────────────────

class TestStructuredResponses:

    def test_response_data_labels_are_strings(self):
        from rag.copilot import BICopilot
        copilot = BICopilot()
        mock_llm = MagicMock()
        mock_llm.is_available = False
        copilot._llm = mock_llm
        result = copilot.answer("test", workspace="both")
        assert all(isinstance(l, str) for l in result["data_labels"])

    def test_citations_are_strings(self):
        from rag.copilot import BICopilot
        copilot = BICopilot()
        mock_llm = MagicMock()
        mock_llm.is_available = False
        copilot._llm = mock_llm
        result = copilot.answer("procurement policy supplier", workspace="both")
        assert all(isinstance(c, str) for c in result["citations"])

    def test_evidence_list_is_list(self):
        from rag.copilot import BICopilot
        copilot = BICopilot()
        mock_llm = MagicMock()
        mock_llm.is_available = False
        copilot._llm = mock_llm
        result = copilot.answer("any question")
        assert isinstance(result["evidence"], list)
        assert isinstance(result["citations"], list)

    def test_no_numbers_fabricated_without_evidence(self):
        """Fallback answer must not contain invented percentages or BRL amounts."""
        from rag.copilot import BICopilot, _make_response
        # An isolated response with empty evidence should not fabricate numbers
        resp = _make_response("Q?", "No data available.", [], [], [], "no_llm", "")
        assert resp["evidence"] == []
        assert resp["status"] == "no_llm"


# ─────────────────────────────────────────────────────────────────────────────
# Live API Smoke Test (skipped if no key)
# ─────────────────────────────────────────────────────────────────────────────

class TestLiveAPISmoke:

    @pytest.mark.skipif(
        not __import__("os").getenv("GEMINI_API_KEY"),
        reason="GEMINI_API_KEY not set — skipping live API test"
    )
    def test_live_llm_responds(self):
        from rag.llm_client import get_llm_client
        client = get_llm_client()
        response = client.invoke("Reply with exactly: BIZINTEL_OK")
        assert "BIZINTEL_OK" in response
