"""
BizIntel AI — SQLAlchemy ORM Models (Phase 1)
All schemas: ecommerce, pharma, synthetic, system

These models define the full database schema; migration via Alembic.
"""

from datetime import datetime, date
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    Boolean, Column, Date, DateTime, Float, Integer,
    Numeric, SmallInteger, String, Text, ForeignKey,
    UniqueConstraint, Index, CheckConstraint, JSON,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


# ═══════════════════════════════════════════════════════════════════════════════
# SYSTEM SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════

class User(Base):
    __tablename__ = "users"
    __table_args__ = {"schema": "system"}

    user_id        = Column(Integer, primary_key=True, autoincrement=True)
    email          = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password= Column(String(255), nullable=False)
    full_name      = Column(String(200))
    role           = Column(String(20), nullable=False, default="analyst")  # admin|analyst|viewer
    created_at     = Column(DateTime, default=datetime.utcnow)
    is_active      = Column(Boolean, default=True)

    ingestion_logs = relationship("IngestionLog", back_populates="user")
    agent_logs     = relationship("AgentExecutionLog", back_populates="user")
    documents      = relationship("Document", back_populates="user")


class IngestionLog(Base):
    __tablename__ = "ingestion_log"
    __table_args__ = {"schema": "system"}

    log_id        = Column(Integer, primary_key=True, autoincrement=True)
    user_id       = Column(Integer, ForeignKey("system.users.user_id"), nullable=True)
    file_name     = Column(String(255))
    domain        = Column(String(20))   # ecommerce | pharma | synthetic
    table_name    = Column(String(100))
    rows_inserted = Column(Integer, default=0)
    rows_skipped  = Column(Integer, default=0)
    status        = Column(String(20))   # success | partial | failed
    error_message = Column(Text)
    ingested_at   = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="ingestion_logs")


class AgentExecutionLog(Base):
    __tablename__ = "agent_execution_log"
    __table_args__ = {"schema": "system"}

    execution_id  = Column(Integer, primary_key=True, autoincrement=True)
    user_id       = Column(Integer, ForeignKey("system.users.user_id"), nullable=True)
    session_id    = Column(String(64))
    question      = Column(Text)
    nodes_visited = Column(JSON)
    tool_calls    = Column(JSON)
    final_answer  = Column(Text)
    tokens_used   = Column(Integer, default=0)
    latency_ms    = Column(Integer, default=0)
    created_at    = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="agent_logs")


class SimulationLog(Base):
    __tablename__ = "simulation_log"
    __table_args__ = {"schema": "system"}

    simulation_id = Column(Integer, primary_key=True, autoincrement=True)
    workspace     = Column(String(20))
    parameters    = Column(JSON)
    baseline      = Column(JSON)
    simulated     = Column(JSON)
    created_at    = Column(DateTime, default=datetime.utcnow)


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = {"schema": "system"}

    doc_id          = Column(Integer, primary_key=True, autoincrement=True)
    user_id         = Column(Integer, ForeignKey("system.users.user_id"), nullable=True)
    file_name       = Column(String(255))
    domain          = Column(String(20))
    chunk_count     = Column(Integer, default=0)
    uploaded_at     = Column(DateTime, default=datetime.utcnow)
    faiss_index_key = Column(String(100))

    user = relationship("User", back_populates="documents")


# ═══════════════════════════════════════════════════════════════════════════════
# ECOMMERCE SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════

class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (
        Index("ix_ec_customers_unique_id", "customer_unique_id"),
        Index("ix_ec_customers_state",     "state"),
        {"schema": "ecommerce"},
    )

    customer_id        = Column(String(32), primary_key=True)
    customer_unique_id = Column(String(32), nullable=False)
    zip_code_prefix    = Column(String(8))
    city               = Column(String(100))
    state              = Column(String(2))

    orders = relationship("Order", back_populates="customer")


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        Index("ix_ec_orders_purchase_ts",   "order_purchase_timestamp"),
        Index("ix_ec_orders_customer_id",   "customer_id"),
        Index("ix_ec_orders_status",        "order_status"),
        {"schema": "ecommerce"},
    )

    order_id                      = Column(String(32), primary_key=True)
    customer_id                   = Column(String(32), ForeignKey("ecommerce.customers.customer_id"), nullable=False)
    order_status                  = Column(String(20))
    order_purchase_timestamp      = Column(DateTime)
    order_approved_at             = Column(DateTime)
    order_delivered_carrier_date  = Column(DateTime)
    order_delivered_customer_date = Column(DateTime)
    order_estimated_delivery_date = Column(DateTime)

    customer = relationship("Customer", back_populates="orders")
    items    = relationship("OrderItem", back_populates="order")
    payments = relationship("OrderPayment", back_populates="order")
    reviews  = relationship("OrderReview", back_populates="order")


class OrderItem(Base):
    __tablename__ = "order_items"
    __table_args__ = (
        Index("ix_ec_order_items_product",  "product_id"),
        Index("ix_ec_order_items_seller",   "seller_id"),
        {"schema": "ecommerce"},
    )

    order_id            = Column(String(32), ForeignKey("ecommerce.orders.order_id"), primary_key=True)
    order_item_id       = Column(SmallInteger, primary_key=True)
    product_id          = Column(String(32), ForeignKey("ecommerce.products.product_id"), nullable=False)
    seller_id           = Column(String(32), ForeignKey("ecommerce.sellers.seller_id"), nullable=False)
    shipping_limit_date = Column(DateTime)
    price               = Column(Numeric(10, 2))
    freight_value       = Column(Numeric(10, 2))

    order   = relationship("Order",   back_populates="items")
    product = relationship("Product", back_populates="order_items")
    seller  = relationship("Seller",  back_populates="order_items")


class OrderPayment(Base):
    __tablename__ = "order_payments"
    __table_args__ = {"schema": "ecommerce"}

    order_id             = Column(String(32), ForeignKey("ecommerce.orders.order_id"), primary_key=True)
    payment_sequential   = Column(SmallInteger, primary_key=True)
    payment_type         = Column(String(20))
    payment_installments = Column(SmallInteger)
    payment_value        = Column(Numeric(10, 2))

    order = relationship("Order", back_populates="payments")


class OrderReview(Base):
    __tablename__ = "order_reviews"
    __table_args__ = (
        CheckConstraint("review_score BETWEEN 1 AND 5", name="ck_review_score"),
        {"schema": "ecommerce"},
    )

    review_id               = Column(String(32), primary_key=True)
    order_id                = Column(String(32), ForeignKey("ecommerce.orders.order_id"), nullable=False, index=True)
    review_score            = Column(SmallInteger)
    review_comment_title    = Column(Text)
    review_comment_message  = Column(Text)
    review_creation_date    = Column(DateTime)
    review_answer_timestamp = Column(DateTime)

    order = relationship("Order", back_populates="reviews")


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        Index("ix_ec_products_category", "product_category_name"),
        {"schema": "ecommerce"},
    )

    product_id                 = Column(String(32), primary_key=True)
    product_category_name      = Column(String(100))
    product_category_name_en   = Column(String(100))
    product_name_length        = Column(SmallInteger)
    product_description_length = Column(SmallInteger)
    product_photos_qty         = Column(SmallInteger)
    product_weight_g           = Column(Integer)
    product_length_cm          = Column(SmallInteger)
    product_height_cm          = Column(SmallInteger)
    product_width_cm           = Column(SmallInteger)

    order_items       = relationship("OrderItem",       back_populates="product")
    product_costs     = relationship("ProductCost",     back_populates="product")
    inventory_snapshots = relationship("InventorySnapshot", back_populates="product")


class Seller(Base):
    __tablename__ = "sellers"
    __table_args__ = {"schema": "ecommerce"}

    seller_id       = Column(String(32), primary_key=True)
    zip_code_prefix = Column(String(8))
    city            = Column(String(100))
    state           = Column(String(2), index=True)

    order_items = relationship("OrderItem", back_populates="seller")


class Geolocation(Base):
    __tablename__ = "geolocations"
    __table_args__ = {"schema": "ecommerce"}

    zip_code_prefix = Column(String(8), primary_key=True)
    lat             = Column(Float)
    lng             = Column(Float)
    city            = Column(String(100))
    state           = Column(String(2))


# ═══════════════════════════════════════════════════════════════════════════════
# PHARMA SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════

class DrugCategory(Base):
    __tablename__ = "drug_categories"
    __table_args__ = {"schema": "pharma"}

    atc_code    = Column(String(10), primary_key=True)
    atc_name    = Column(String(200))
    description = Column(Text)

    daily_sales   = relationship("DailySale",   back_populates="drug")
    monthly_sales = relationship("MonthlySale", back_populates="drug")
    weekly_sales  = relationship("WeeklySale",  back_populates="drug")
    hourly_sales  = relationship("HourlySale",  back_populates="drug")


class DailySale(Base):
    __tablename__ = "daily_sales"
    __table_args__ = (
        Index("ix_ph_daily_sales_date", "sale_date"),
        {"schema": "pharma"},
    )

    sale_date    = Column(Date, primary_key=True)
    atc_code     = Column(String(10), ForeignKey("pharma.drug_categories.atc_code"), primary_key=True)
    quantity_sold= Column(Numeric(12, 4))
    year         = Column(SmallInteger)
    month        = Column(SmallInteger)
    weekday_name = Column(String(12))

    drug = relationship("DrugCategory", back_populates="daily_sales")


class HourlySale(Base):
    __tablename__ = "hourly_sales"
    __table_args__ = (
        Index("ix_ph_hourly_sales_dt", "sale_datetime"),
        {"schema": "pharma"},
    )

    sale_datetime = Column(DateTime, primary_key=True)
    atc_code      = Column(String(10), ForeignKey("pharma.drug_categories.atc_code"), primary_key=True)
    quantity_sold = Column(Numeric(12, 4))
    year          = Column(SmallInteger)
    month         = Column(SmallInteger)
    hour          = Column(SmallInteger)

    drug = relationship("DrugCategory", back_populates="hourly_sales")


class MonthlySale(Base):
    __tablename__ = "monthly_sales"
    __table_args__ = {"schema": "pharma"}

    sale_month    = Column(Date, primary_key=True)   # First day of month
    atc_code      = Column(String(10), ForeignKey("pharma.drug_categories.atc_code"), primary_key=True)
    quantity_sold = Column(Numeric(12, 4))

    drug = relationship("DrugCategory", back_populates="monthly_sales")


class WeeklySale(Base):
    __tablename__ = "weekly_sales"
    __table_args__ = {"schema": "pharma"}

    week_start_date = Column(Date, primary_key=True)
    atc_code        = Column(String(10), ForeignKey("pharma.drug_categories.atc_code"), primary_key=True)
    quantity_sold   = Column(Numeric(12, 4))

    drug = relationship("DrugCategory", back_populates="weekly_sales")


# ═══════════════════════════════════════════════════════════════════════════════
# SYNTHETIC SCHEMA
# ═══════════════════════════════════════════════════════════════════════════════

class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = {"schema": "synthetic"}

    supplier_id       = Column(String(20), primary_key=True)
    supplier_name     = Column(String(200))
    country           = Column(String(100))
    domain            = Column(String(20))   # ecommerce | pharma
    avg_lead_days     = Column(SmallInteger)
    min_lead_days     = Column(SmallInteger)
    max_lead_days     = Column(SmallInteger)
    reliability_score = Column(Numeric(5, 3))
    payment_terms_days= Column(SmallInteger)
    is_synthetic      = Column(Boolean, default=True)
    synthetic_seed    = Column(Integer)
    generated_at      = Column(String(20))


class ProductCost(Base):
    __tablename__ = "product_costs"
    __table_args__ = (
        Index("ix_syn_product_costs_product", "product_id"),
        {"schema": "synthetic"},
    )

    id              = Column(Integer, primary_key=True, autoincrement=True)
    product_id      = Column(String(32), ForeignKey("ecommerce.products.product_id"), nullable=False)
    unit_cost_brl   = Column(Numeric(10, 2))
    cost_ratio      = Column(Numeric(6, 4))
    supplier_id     = Column(String(20))
    effective_from  = Column(Date)
    currency        = Column(String(5), default="BRL")
    is_synthetic    = Column(Boolean, default=True)
    synthetic_seed  = Column(Integer)
    generated_at    = Column(String(20))
    note            = Column(Text)

    product = relationship("Product", back_populates="product_costs")


class OrderItemDiscount(Base):
    __tablename__ = "order_item_discounts"
    __table_args__ = (
        UniqueConstraint("order_id", "order_item_id", name="uq_order_item_discount"),
        {"schema": "synthetic"},
    )

    id             = Column(Integer, primary_key=True, autoincrement=True)
    order_id       = Column(String(32), nullable=False, index=True)
    order_item_id  = Column(SmallInteger, nullable=False)
    product_id     = Column(String(32))
    discount_pct   = Column(Numeric(5, 2))
    discount_brl   = Column(Numeric(10, 2))
    is_synthetic   = Column(Boolean, default=True)
    synthetic_seed = Column(Integer)
    generated_at   = Column(String(20))
    note           = Column(Text)


class InventorySnapshot(Base):
    __tablename__ = "inventory_snapshots"
    __table_args__ = (
        UniqueConstraint("product_id", "snapshot_date", name="uq_ec_inventory"),
        Index("ix_syn_inv_product", "product_id"),
        Index("ix_syn_inv_date",    "snapshot_date"),
        {"schema": "synthetic"},
    )

    id                  = Column(Integer, primary_key=True, autoincrement=True)
    product_id          = Column(String(32), ForeignKey("ecommerce.products.product_id"), nullable=False)
    snapshot_date       = Column(Date, nullable=False)
    opening_stock       = Column(Numeric(12, 2))
    receipts            = Column(Numeric(12, 2))
    units_sold          = Column(Numeric(12, 2))
    simulated_waste     = Column(Numeric(12, 2))
    closing_stock       = Column(Numeric(12, 2))
    reorder_point       = Column(Numeric(12, 2))
    safety_stock        = Column(Numeric(12, 2))
    unit_cost_brl       = Column(Numeric(10, 2))
    inventory_value_brl = Column(Numeric(14, 2))
    is_synthetic        = Column(Boolean, default=True)
    synthetic_seed      = Column(Integer)
    generated_at        = Column(String(20))
    note                = Column(Text)

    product = relationship("Product", back_populates="inventory_snapshots")


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    __table_args__ = (
        Index("ix_syn_po_domain",   "domain"),
        Index("ix_syn_po_date",     "order_date"),
        {"schema": "synthetic"},
    )

    po_id             = Column(String(20), primary_key=True)
    product_id        = Column(String(32))   # product_id or atc_code depending on domain
    supplier_id       = Column(String(20))
    domain            = Column(String(20))
    order_date        = Column(Date)
    expected_delivery = Column(Date)
    actual_delivery   = Column(Date)
    quantity          = Column(Numeric(12, 4))
    unit_cost         = Column(Numeric(10, 4))
    total_cost        = Column(Numeric(14, 4))
    status            = Column(String(20))
    is_synthetic      = Column(Boolean, default=True)
    synthetic_seed    = Column(Integer)
    generated_at      = Column(String(20))
    note              = Column(Text)


class PurchaseReceipt(Base):
    __tablename__ = "purchase_receipts"
    __table_args__ = {"schema": "synthetic"}

    receipt_id        = Column(String(20), primary_key=True)
    po_id             = Column(String(20))
    product_id        = Column(String(32))
    supplier_id       = Column(String(20))
    receipt_date      = Column(Date)
    quantity_ordered  = Column(Numeric(12, 4))
    quantity_received = Column(Numeric(12, 4))
    unit_cost         = Column(Numeric(10, 4))
    total_cost        = Column(Numeric(14, 4))
    domain            = Column(String(20))
    is_synthetic      = Column(Boolean, default=True)
    synthetic_seed    = Column(Integer)
    generated_at      = Column(String(20))
    note              = Column(Text)


class PharmaInventory(Base):
    __tablename__ = "pharma_inventory"
    __table_args__ = (
        UniqueConstraint("atc_code", "inventory_date", name="uq_ph_inventory"),
        Index("ix_syn_ph_inv_date", "inventory_date"),
        {"schema": "synthetic"},
    )

    id                      = Column(Integer, primary_key=True, autoincrement=True)
    atc_code                = Column(String(10), nullable=False)
    inventory_date          = Column(Date, nullable=False)
    opening_stock           = Column(Numeric(12, 4))
    receipts                = Column(Numeric(12, 4))
    observed_sales          = Column(Numeric(12, 4))
    simulated_expiry_waste  = Column(Numeric(12, 4))
    closing_stock           = Column(Numeric(12, 4))
    reorder_point           = Column(Numeric(12, 4))
    safety_stock            = Column(Numeric(12, 4))
    unit_cost_eur           = Column(Numeric(10, 4))
    inventory_value_eur     = Column(Numeric(14, 4))
    is_synthetic            = Column(Boolean, default=True)
    synthetic_seed          = Column(Integer)
    generated_at            = Column(String(20))
    note                    = Column(Text)


class PharmaBatch(Base):
    __tablename__ = "pharma_batches"
    __table_args__ = (
        Index("ix_syn_ph_batch_expiry", "expiry_date"),
        {"schema": "synthetic"},
    )

    batch_id          = Column(String(20), primary_key=True)
    atc_code          = Column(String(10), nullable=False)
    batch_number      = Column(String(50))
    receipt_date      = Column(Date)
    manufacture_date  = Column(Date)
    expiry_date       = Column(Date)
    initial_quantity  = Column(Numeric(12, 4))
    is_synthetic      = Column(Boolean, default=True)
    synthetic_seed    = Column(Integer)
    generated_at      = Column(String(20))
    note              = Column(Text)


class PharmaProductPricing(Base):
    __tablename__ = "pharma_product_pricing"
    __table_args__ = {"schema": "synthetic"}

    atc_code         = Column(String(10), primary_key=True)
    atc_name         = Column(String(200))
    unit_cost_eur    = Column(Numeric(10, 3))
    unit_price_eur   = Column(Numeric(10, 3))
    gross_margin_pct = Column(Numeric(5, 2))
    currency         = Column(String(5), default="EUR")
    is_synthetic     = Column(Boolean, default=True)
    synthetic_seed   = Column(Integer)
    generated_at     = Column(String(20))
    note             = Column(Text)


class BusinessTarget(Base):
    __tablename__ = "business_targets"
    __table_args__ = (
        UniqueConstraint("domain", "target_year", "target_month", "metric_name", "atc_code",
                         name="uq_business_target"),
        {"schema": "synthetic"},
    )

    id           = Column(Integer, primary_key=True, autoincrement=True)
    domain       = Column(String(20), nullable=False)
    target_year  = Column(SmallInteger, nullable=False)
    target_month = Column(SmallInteger, nullable=False)
    atc_code     = Column(String(10))   # pharma only; NULL for ecommerce
    metric_name  = Column(String(100), nullable=False)
    target_value = Column(Numeric(14, 4))
    is_synthetic = Column(Boolean, default=True)
    synthetic_seed = Column(Integer)
    generated_at = Column(String(20))
    note         = Column(Text)


class OperationalCost(Base):
    __tablename__ = "operational_costs"
    __table_args__ = (
        UniqueConstraint("cost_month", "state", name="uq_op_cost"),
        {"schema": "synthetic"},
    )

    id                  = Column(Integer, primary_key=True, autoincrement=True)
    cost_month          = Column(Date, nullable=False)
    state               = Column(String(2), nullable=False)
    warehouse_rent_brl  = Column(Numeric(10, 2))
    warehouse_utilities = Column(Numeric(10, 2))
    logistics_staff_brl = Column(Numeric(10, 2))
    packaging_brl       = Column(Numeric(10, 2))
    other_opex_brl      = Column(Numeric(10, 2))
    is_synthetic        = Column(Boolean, default=True)
    synthetic_seed      = Column(Integer)
    generated_at        = Column(String(20))
    note                = Column(Text)


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"
    __table_args__ = (
        Index("ix_syn_inv_mov_date",    "movement_date"),
        Index("ix_syn_inv_mov_domain",  "domain"),
        {"schema": "synthetic"},
    )

    movement_id    = Column(String(50), primary_key=True)
    product_id     = Column(String(32))   # product_id or atc_code
    domain         = Column(String(20))
    movement_date  = Column(Date)
    movement_type  = Column(String(20))   # receipt | sale | waste | adjustment
    quantity       = Column(Numeric(12, 4))
    unit_cost      = Column(Numeric(10, 4))
    total_cost     = Column(Numeric(14, 4))
    supplier_id    = Column(String(20))
    reference      = Column(String(50))
    is_synthetic   = Column(Boolean, default=True)
    synthetic_seed = Column(Integer)
    generated_at   = Column(String(20))
    note           = Column(Text)
