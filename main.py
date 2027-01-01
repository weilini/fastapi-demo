"""Task Manager API — FastAPI with SQLAlchemy + SQLite + JWT auth."""

from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, Field, StringConstraints, field_validator
from sqlalchemy.orm import Session

from auth import (
    create_access_token,
    decode_access_token,
    hash_password,
    is_supported_password,
    verify_password,
)
from database import Base, SessionLocal, engine
from models import TaskDB, UserDB

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Task Manager API")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


# --- Pydantic models ---

MAX_TASK_ID = 2**63 - 1  # largest integer SQLite can store

TaskTitle = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]


class TaskCreate(BaseModel):
    title: TaskTitle
    done: bool = False


class TaskUpdate(BaseModel):
    title: TaskTitle | None = None
    done: bool | None = None


class TaskResponse(BaseModel):
    id: int
    title: str
    done: bool

    model_config = {"from_attributes": True}


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def password_works_with_bcrypt(cls, value: str) -> str:
        if not is_supported_password(value):
            raise ValueError("Password is longer than 72 bytes or has a null character")
        return value


class UserResponse(BaseModel):
    id: int
    username: str

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- Dependencies ---

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> UserDB:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        username = payload.get("sub")
        if username is None:
            raise credentials_exception
    except Exception:
        raise credentials_exception

    user = db.query(UserDB).filter(UserDB.username == username).first()
    if user is None:
        raise credentials_exception
    return user


def get_own_task(
    task_id: Annotated[int, Path(le=MAX_TASK_ID)],
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskDB:
    """Return the task if it belongs to the current user.

    Someone else's task gives the same 404 as a missing one, so the
    response does not reveal which task ids exist.
    """
    task = (
        db.query(TaskDB)
        .filter(TaskDB.id == task_id, TaskDB.owner_id == current_user.id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


# --- Root + health ---

@app.get("/")
def read_root():
    return {"message": "Hello, World!"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


# --- Auth endpoints ---

@app.post("/register", response_model=UserResponse, status_code=201)
def register(user: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(UserDB).filter(UserDB.username == user.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    new_user = UserDB(
        username=user.username,
        hashed_password=hash_password(user.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@app.post("/login", response_model=Token)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    user = db.query(UserDB).filter(UserDB.username == form.username).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    token = create_access_token({"sub": user.username})
    return {"access_token": token, "token_type": "bearer"}


@app.get("/me", response_model=UserResponse)
def get_me(current_user: UserDB = Depends(get_current_user)):
    return current_user


# --- Task endpoints ---

@app.get("/tasks", response_model=list[TaskResponse])
def list_tasks(
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(TaskDB).filter(TaskDB.owner_id == current_user.id).all()


@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task: TaskDB = Depends(get_own_task)):
    return task


@app.post("/tasks", response_model=TaskResponse, status_code=201)
def create_task(
    task: TaskCreate,
    current_user: UserDB = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db_task = TaskDB(title=task.title, done=task.done, owner_id=current_user.id)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


@app.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    update: TaskUpdate,
    task: TaskDB = Depends(get_own_task),
    db: Session = Depends(get_db),
):
    if update.title is not None:
        task.title = update.title
    if update.done is not None:
        task.done = update.done
    db.commit()
    db.refresh(task)
    return task


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(
    task: TaskDB = Depends(get_own_task),
    db: Session = Depends(get_db),
):
    db.delete(task)
    db.commit()
