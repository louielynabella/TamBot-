from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("")
def list_users(db: Session = Depends(get_db)):
    # TODO: admin-only once auth exists. Never return password_hash.
    users = db.scalars(select(User).order_by(User.username)).all()
    return [
        {"id": u.id, "username": u.username, "displayName": u.display_name, "role": u.role.value}
        for u in users
    ]


@router.get("/me")
def current_user():
    # TODO(auth): resolve from the session/token. Fake admin until then.
    return {"initials": "JR", "name": "J. Reyes, RPh", "role": "Pharmacy admin", "fake": True}
