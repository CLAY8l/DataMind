from typing import Dict, List, Any, Optional
from rapidfuzz import fuzz, process
from app.canonical_schema import get_canonical_schema


class SchemaMapper:
    """
    Handles mapping incoming dataset columns/fields to the canonical e-commerce schema
    using exact matching and fuzzy matching (rapidfuzz).
    """

    def __init__(self, confidence_threshold: float = 80.0):
        self.confidence_threshold = confidence_threshold

    def map_columns(self, entity_name: str, incoming_columns: List[str]) -> Dict[str, Any]:
        """
        Maps a list of incoming column names to the canonical fields of the given entity.
        Returns a detailed report of matched fields, confidence scores, and unmapped columns.
        """
        schema = get_canonical_schema(entity_name)
        if not schema:
            raise ValueError(f"Unknown entity type: '{entity_name}'")

        # Build lookup maps
        # 1. Exact canonical fields (direct name match)
        canonical_fields_set = set(schema.required_fields) | set(schema.synonyms.keys())

        mapping_results: Dict[str, Optional[Dict[str, Any]]] = {}
        unmapped_columns: List[str] = []
        matched_canonical_fields = set()

        normalized_incoming = {col: col.strip().lower().replace(" ", "_").replace("-", "_") for col in incoming_columns}
        remaining_columns = list(incoming_columns)

        # Step 1: Strict Exact Matching against the canonical field names themselves
        for col in incoming_columns:
            norm_col = normalized_incoming[col]
            matched = False
            
            for canonical_field in canonical_fields_set:
                if norm_col == canonical_field.lower().replace(" ", "_").replace("-", "_"):
                    mapping_results[col] = {
                        "canonical_field": canonical_field,
                        "match_type": "exact",
                        "confidence": 100.0
                    }
                    matched_canonical_fields.add(canonical_field)
                    remaining_columns.remove(col)
                    matched = True
                    break
            
            if matched:
                continue

        # Step 2: Fuzzy matching using rapidfuzz for remaining columns against synonyms and terms
        flat_choices = {}
        for canonical_field in canonical_fields_set:
            # Map canonical field itself
            flat_choices[canonical_field.lower()] = canonical_field
            # Map synonyms
            syns = schema.synonyms.get(canonical_field, [])
            for syn in syns:
                flat_choices[syn.lower()] = canonical_field

        choice_keys = list(flat_choices.keys())

        for col in remaining_columns:
            norm_col = col.strip().lower().replace(" ", "_").replace("-", "_")
            
            best_match = process.extractOne(
                norm_col,
                choice_keys,
                scorer=fuzz.WRatio
            )
            
            if best_match:
                matched_term, score, _ = best_match
                if score >= self.confidence_threshold:
                    canonical_field = flat_choices[matched_term]
                    mapping_results[col] = {
                        "canonical_field": canonical_field,
                        "match_type": "fuzzy",
                        "matched_term": matched_term,
                        "confidence": round(float(score), 2)
                    }
                    matched_canonical_fields.add(canonical_field)
                else:
                    mapping_results[col] = {
                        "canonical_field": None,
                        "match_type": "unmapped",
                        "confidence": round(float(score), 2)
                    }
                    unmapped_columns.append(col)
            else:
                mapping_results[col] = {
                    "canonical_field": None,
                    "match_type": "unmapped",
                    "confidence": 0.0
                }
                unmapped_columns.append(col)

        # Check for missing required fields
        missing_required = [req for req in schema.required_fields if req not in matched_canonical_fields]

        return {
            "entity_name": entity_name,
            "mappings": mapping_results,
            "unmapped_columns": unmapped_columns,
            "missing_required_fields": missing_required,
            "is_valid": len(missing_required) == 0
        }
