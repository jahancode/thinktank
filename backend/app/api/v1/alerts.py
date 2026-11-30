from uuid import UUID
"""
Keyword alert endpoints: CRUD operations for user alerts.
"""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.alert import AlertCreate, AlertUpdate, AlertResponse
from app.services import alert as alert_service


router = APIRouter()


@router.get("", response_model=list[AlertResponse])
async def list_alerts(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    List all alerts for current user.
    """
    return await alert_service.list_user_alerts(db, current_user.id)


@router.post("", response_model=AlertResponse, status_code=status.HTTP_201_CREATED)
async def create_alert(
    alert_data: AlertCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Create a new keyword alert.

    Quota limits apply based on subscription tier.
    """
    return await alert_service.create_alert(db, current_user.id, alert_data)


@router.patch("/{alert_id}", response_model=AlertResponse)
async def update_alert(
    alert_id: UUID,
    alert_update: AlertUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Update an existing alert.
    """
    return await alert_service.update_alert(
        db, alert_id, current_user.id, alert_update
    )


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert(
    alert_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Delete an alert.
    """
    await alert_service.delete_alert(db, alert_id, current_user.id)
    return None
