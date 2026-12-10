from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.common.response import Response
from app.database import get_db
from app.dependencies.auth import get_current_admin, get_current_user
from app.models.user import User
from app.schemas.reservation import ReservationCreateRequest
from app.services import reservation_service

router = APIRouter(prefix='/reservation',tags=['实验室预约接口'])

@router.post("")
def create_reservation(
        data:ReservationCreateRequest,
        db:Session = Depends(get_db),
        current_user:User = Depends(get_current_user)):
    reservation_service.CreateReservation(db,current_user,data)
    return Response.success()