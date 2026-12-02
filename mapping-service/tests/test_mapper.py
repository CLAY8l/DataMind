import pytest
from fastapi.testclient import TestClient
from app.mapper import SchemaMapper
from app.main import app

client = TestClient(app)


def test_schema_mapper_exact():
    mapper = SchemaMapper(confidence_threshold=75.0)
    # Provide all required fields for 'customers': customer_id, email, signup_date
    result = mapper.map_columns("customers", ["customer_id", "email", "signup_date", "unknown_col"])
    
    assert result["is_valid"] is True
    assert result["mappings"]["customer_id"]["match_type"] == "exact"
    assert result["mappings"]["email"]["match_type"] == "exact"
    assert result["mappings"]["signup_date"]["match_type"] == "exact"
    assert "unknown_col" in result["unmapped_columns"]


def test_schema_mapper_fuzzy():
    mapper = SchemaMapper(confidence_threshold=75.0)
    # Use synonyms that are NOT identical to the canonical field names to trigger fuzzy matching
    # (e.g., cust_id for customer_id, contact_email for email, registered_at for signup_date)
    result = mapper.map_columns("customers", ["cust_id", "contact_email", "registered_at"])
    
    assert result["is_valid"] is True
    assert result["mappings"]["cust_id"]["canonical_field"] == "customer_id"
    assert result["mappings"]["cust_id"]["match_type"] == "fuzzy"
    assert result["mappings"]["contact_email"]["canonical_field"] == "email"
    assert result["mappings"]["registered_at"]["canonical_field"] == "signup_date"


def test_schema_mapper_missing_required():
    mapper = SchemaMapper(confidence_threshold=75.0)
    # Missing required 'signup_date'
    result = mapper.map_columns("customers", ["customer_id", "email"])
    
    assert result["is_valid"] is False
    assert "signup_date" in result["missing_required_fields"]


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "mapping-service"


def test_entities_endpoint():
    response = client.get("/entities")
    assert response.status_code == 200
    data = response.json()
    assert "entities" in data
    assert "customers" in data["entities"]
    assert "products" in data["entities"]


def test_map_endpoint_success():
    payload = {
        "entity_name": "products",
        "columns": ["product_id", "name", "price"],
        "confidence_threshold": 75.0
    }
    response = client.post("/map", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_valid"] is True
    assert data["mappings"]["product_id"]["canonical_field"] == "product_id"


def test_map_endpoint_bad_entity():
    payload = {
        "entity_name": "invalid_entity",
        "columns": ["id", "name"]
    }
    response = client.post("/map", json=payload)
    assert response.status_code == 400
