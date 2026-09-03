import re
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from database import get_db
from models import User
from utils import get_password_hash, verify_password, create_access_token

auth_bp = APIRouter(prefix="/api/auth", tags=["auth"])

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

class RegisterRequest(BaseModel):
    name: str = ""
    email: str = ""
    password: str = ""

class LoginRequest(BaseModel):
    email: str = ""
    password: str = ""

@auth_bp.post("/register", status_code=status.HTTP_201_CREATED)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    name = data.name.strip()
    email = data.email.strip().lower()
    password = data.password

    errors = {}
    if not name:
        errors["name"] = "Name is required."
    if not email or not EMAIL_RE.match(email):
        errors["email"] = "A valid email is required."
    if not password or len(password) < 8:
        errors["password"] = "Password must be at least 8 characters."

    if errors:
        raise HTTPException(status_code=400, detail={"errors": errors})

    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail={"errors": {"email": "An account with this email already exists."}})

    password_hash = get_password_hash(password)
    user = User(name=name, email=email, password_hash=password_hash)
    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail={"errors": {"email": "An account with this email already exists."}})

    token = create_access_token(data={"sub": str(user.id)})
    return {"token": token, "user": user.to_dict()}

@auth_bp.post("/login")
def login(data: LoginRequest, db: Session = Depends(get_db)):
    email = data.email.strip().lower()
    password = data.password

    if not email or not password:
        raise HTTPException(status_code=400, detail={"errors": {"form": "Email and password are required."}})

    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail={"errors": {"form": "Invalid email or password."}})

    token = create_access_token(data={"sub": str(user.id)})
    return {"token": token, "user": user.to_dict()}
