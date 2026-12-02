from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class CanonicalEntitySchema(BaseModel):
    entity_name: str
    required_fields: List[str]
    synonyms: Dict[str, List[str]]


# Definitive E-Commerce Canonical Schema definitions as per architecture requirements
CANONICAL_ENTITIES: Dict[str, CanonicalEntitySchema] = {
    "customers": CanonicalEntitySchema(
        entity_name="customers",
        required_fields=["customer_id", "email", "signup_date"],
        synonyms={
            "customer_id": ["id", "cust_id", "client_id", "user_id", "customer_key"],
            "email": ["email_address", "mail", "contact_email", "user_email"],
            "signup_date": ["registered_at", "created_at", "join_date", "registration_date", "signup_timestamp"],
            "first_name": ["fname", "given_name", "firstname"],
            "last_name": ["lname", "surname", "family_name", "lastname"],
            "country": ["nation", "region", "market", "billing_country"]
        }
    ),
    "products": CanonicalEntitySchema(
        entity_name="products",
        required_fields=["product_id", "name", "price"],
        synonyms={
            "product_id": ["prod_id", "item_id", "sku", "product_code"],
            "name": ["product_name", "title", "item_name", "product_title"],
            "price": ["unit_price", "amount", "cost", "selling_price", "retail_price"],
            "category": ["product_category", "department", "product_type", "genre"],
            "brand": ["manufacturer", "supplier", "vendor"]
        }
    ),
    "orders": CanonicalEntitySchema(
        entity_name="orders",
        required_fields=["order_id", "customer_id", "order_date", "total_amount"],
        synonyms={
            "order_id": ["ord_id", "transaction_id", "purchase_id", "invoice_id"],
            "customer_id": ["cust_id", "client_id", "user_id", "buyer_id"],
            "order_date": ["purchase_date", "created_at", "transaction_date", "order_timestamp"],
            "total_amount": ["order_total", "amount", "revenue", "grand_total", "total_price"],
            "status": ["order_status", "state", "fulfillment_status", "payment_status"]
        }
    ),
    "order_items": CanonicalEntitySchema(
        entity_name="order_items",
        required_fields=["order_item_id", "order_id", "product_id", "quantity", "unit_price"],
        synonyms={
            "order_item_id": ["item_id", "line_item_id", "detail_id"],
            "order_id": ["ord_id", "transaction_id", "invoice_id"],
            "product_id": ["prod_id", "sku", "item_id"],
            "quantity": ["qty", "count", "units", "amount_purchased"],
            "unit_price": ["price", "item_price", "selling_price"]
        }
    ),
    "sessions": CanonicalEntitySchema(
        entity_name="sessions",
        required_fields=["session_id", "customer_id", "start_time"],
        synonyms={
            "session_id": ["sess_id", "visit_id", "browsing_session_id"],
            "customer_id": ["user_id", "cust_id", "visitor_id"],
            "start_time": ["session_start", "visit_time", "timestamp", "login_time"],
            "duration": ["session_duration", "time_spent", "visit_length"],
            "channel": ["traffic_source", "source", "medium", "campaign", "referrer"]
        }
    ),
    "marketing_spend": CanonicalEntitySchema(
        entity_name="marketing_spend",
        required_fields=["date", "channel", "spend"],
        synonyms={
            "date": ["spend_date", "day", "timestamp", "campaign_date"],
            "channel": ["platform", "ad_channel", "source", "medium", "vendor"],
            "spend": ["cost", "ad_spend", "budget_spent", "amount_spent", "investment"]
        }
    )
}


def get_canonical_schema(entity_name: str) -> Optional[CanonicalEntitySchema]:
    return CANONICAL_ENTITIES.get(entity_name)


def list_canonical_entities() -> List[str]:
    return list(CANONICAL_ENTITIES.keys())
