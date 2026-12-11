from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import authenticate_user, create_access_token
from app.database.base import get_db
from app.models.user import User
from app.schemas import LoginRequest, TokenResponse, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(request.email, request.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    db_user = db.query(User).filter(User.id == user["id"]).first()
    if not db_user:
        db_user = User(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            hashed_password=user["password"],
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)

    token = create_access_token(
        data={"sub": str(user["id"]), "email": user["email"], "name": user["name"]}
    )

    return TokenResponse(
        access_token=token,
        user=UserResponse(id=user["id"], email=user["email"], name=user["name"]),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=current_user["id"],
        email=current_user["email"],
        name=current_user["name"],
    )
