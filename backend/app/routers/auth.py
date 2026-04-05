from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.auth.jwt import hash_password, verify_password, create_access_token, get_current_user
from app.schemas.common import ApiResponse
from app.schemas.user import (
    LoginRequest, RegisterRequest, PasswordChangeRequest,
    LoginResponse, UserResponse,
)
from app.config import get_settings

settings = get_settings()
router = APIRouter(prefix="/api/auth", tags=["인증"])


@router.post("/login", response_model=ApiResponse[LoginResponse])
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == req.username, User.is_active == True).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="아이디 또는 비밀번호가 일치하지 않습니다")

    token = create_access_token(user)
    return ApiResponse(
        data=LoginResponse(
            access_token=token,
            expires_in=settings.JWT_EXPIRE_HOURS * 3600,
            user=UserResponse.model_validate(user),
        )
    )


@router.post("/register", status_code=201, response_model=ApiResponse[UserResponse])
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == req.username).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="이미 사용 중인 아이디입니다")

    user = User(
        username=req.username,
        password_hash=hash_password(req.password),
        name=req.name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return ApiResponse(data=UserResponse.model_validate(user), message="회원가입이 완료되었습니다")


@router.get("/me", response_model=ApiResponse[UserResponse])
def get_me(current_user: User = Depends(get_current_user)):
    return ApiResponse(data=UserResponse.model_validate(current_user))


@router.put("/password", response_model=ApiResponse)
def change_password(
    req: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(req.current_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="현재 비밀번호가 일치하지 않습니다")

    current_user.password_hash = hash_password(req.new_password)
    db.commit()

    return ApiResponse(message="비밀번호가 변경되었습니다")


@router.get("/users", response_model=ApiResponse[list[UserResponse]])
def get_users(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    users = db.query(User).filter(User.is_active == True).all()
    return ApiResponse(data=[UserResponse.model_validate(u) for u in users])
