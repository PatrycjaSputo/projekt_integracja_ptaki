from datetime import timedelta
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from src import schemas, crud, auth
from src.database import get_db

# Create a router instance with a common prefix and tag
router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/login", response_model=schemas.Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Authenticate user and return a JWT token."""
    user = crud.get_user_by_username(db, username=form_data.username)

    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )
    return {
        "access_token": access_token, 
        "token_type": "bearer",
        "user": user
    }

@router.post("/roles", response_model=schemas.UserRoleResponse)
def create_role(role: schemas.UserRoleCreate, db: Session = Depends(get_db)):
    """Create a new user role (e.g., 'admin', 'researcher')."""
    return crud.create_user_role(db=db, role=role)

@router.get("/roles", response_model=List[schemas.UserRoleResponse])
def get_all_roles(db: Session = Depends(get_db)):
    """Retrieve all available user roles."""
    return crud.get_roles(db)

@router.post("/register", response_model=schemas.UserResponse)
def register_user(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """Register a new user. Passwords will be securely hashed."""
    db_user = crud.get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")

    # Ensure the role exists
    from .. import models
    role_exists = db.query(models.UserRole).filter(models.UserRole.id == user.role_id).first()
    if not role_exists:
        raise HTTPException(status_code=400, detail="Provided role_id does not exist")

    return crud.create_user(db=db, user=user)