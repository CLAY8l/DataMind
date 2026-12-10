from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user_id
from app.database import get_db
from app.repositories.dataset_repository import DatasetRepository

router = APIRouter(prefix="/datasets", tags=["Datasets"])


@router.get("/{dataset_id}/access", status_code=204)
def verify_dataset_access(
    dataset_id: str,
    owner_id: str = Depends(get_current_user_id),
    db: Session = Depends(get_db),
) -> Response:
    dataset = DatasetRepository(db).get_owned(dataset_id, owner_id)
    if dataset is None:
        raise HTTPException(
            status_code=403,
            detail="You do not have access to this dataset.",
        )
    return Response(status_code=204)
