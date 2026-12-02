from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

from app.canonical_schema import list_canonical_entities, get_canonical_schema
from app.mapper import SchemaMapper

app = FastAPI(
    title="DataMind Mapping Service",
    description="Microservice responsible for mapping and validating incoming e-commerce dataset columns against the canonical schema.",
    version="1.0.0"
)

mapper = SchemaMapper(confidence_threshold=75.0)


class MappingRequest(BaseModel):
    entity_name: str = Field(..., description="Target canonical entity name (e.g., customers, products, orders)")
    columns: List[str] = Field(..., description="List of incoming column/field names to map")
    confidence_threshold: Optional[float] = Field(75.0, description="Minimum fuzzy matching confidence threshold (0-100)")


@app.get("/health", status_code=status.HTTP_200_OK)
def health_check():
    """Health check endpoint to verify the service is running."""
    return {"status": "healthy", "service": "mapping-service"}


@app.get("/entities", status_code=status.HTTP_200_OK)
def get_entities():
    """List all available canonical entities and their schemas."""
    entities = list_canonical_entities()
    result = {}
    for ent in entities:
        schema = get_canonical_schema(ent)
        if schema:
            result[ent] = {
                "required_fields": schema.required_fields,
                "synonyms_count": len(schema.synonyms)
            }
    return {"entities": result}


@app.post("/map", status_code=status.HTTP_200_OK)
def map_dataset_columns(payload: MappingRequest):
    """
    Map incoming dataset columns against a canonical entity schema using exact & fuzzy matching.
    """
    try:
        custom_mapper = SchemaMapper(confidence_threshold=payload.confidence_threshold)
        result = custom_mapper.map_columns(payload.entity_name, payload.columns)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An unexpected error occurred during mapping: {str(e)}"
        )
