from typing import AsyncGenerator
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
import string
import random
from typing import Any, Optional
import uvicorn
from sqlalchemy import DateTime
from datetime import datetime
from fastapi.responses import RedirectResponse
from contextlib import asynccontextmanager
from sqlalchemy import String, Integer, select, JSON
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
    AsyncEngine
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from jose import jwt
from datetime import datetime, timedelta, timezone
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
import asyncio
from sqlalchemy import delete

DATABASE_URL = f"sqlite+aiosqlite:///./Links.db"

engine: AsyncEngine = create_async_engine(
    DATABASE_URL,
    echo=True,
    future=True
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield

    await engine.dispose()


class Base(DeclarativeBase):
    type_annotation_map = {
        dict[str, Any]: JSON
    }
    pass


class Request(BaseModel):
    links: str = Field(str, description="Links")
    alias: Optional[str] = None
    expires_in: int



class User(Base):
    __tablename__="users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True)
    password: Mapped[str]


class Links(Base):
    __tablename__ = "Links"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
        autoincrement=True,
    )
    user_id: Mapped[Optional[int]] = mapped_column(nullable=True)
    links: Mapped[str]
    short_links: Mapped[str] = mapped_column(String,
        unique=True,
        index=True)

    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    click_count: Mapped[int] = mapped_column(Integer, default=0)
    last_used: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

class UserCreate(BaseModel):
    email: str
    password: str


class UserLogin(BaseModel):
    email: str
    password: str


password_hash = PasswordHash.recommended()


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def hash_password(password: str):
    return password_hash.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return password_hash.verify(plain, hashed)


SECRET_KEY = "SECRET"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60


async def check_links_activity(short_code: str, times): 
        await asyncio.sleep(times)

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(Links).where(Links.short_links == short_code)
            )
            link = result.scalar_one_or_none()

            if link:
                await session.delete(link)
                await session.commit()


def create_access_token(data: dict, expires_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


app = FastAPI(title="Shorten_links", lifespan=lifespan)


def generate_short_code(length=6):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choice(chars) for _ in range(length))


async def create_unique_code(session: AsyncSession, length: int = 6):
    while True:
        code = generate_short_code(length)
        result = await session.execute(select(Links).where(Links.short_links == code))
        link = result.scalar_one_or_none()
        if link is None:
            return code


@app.post("/register")
async def register(user: UserCreate, session: AsyncSession = Depends(get_db)):
    result = await session.execute(
        select(User).where(User.email == user.email)
    )
    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(status_code=400, detail="User already exists")

    new_user = User(
        email=user.email,
        password=hash_password(user.password)
    )

    session.add(new_user)
    await session.commit()

    return {"message": "User created"}


@app.post("/login")
async def login(user: UserLogin, session: AsyncSession = Depends(get_db)):
    result = await session.execute(
        select(User).where(User.email == user.email)
    )

    db_user = result.scalar_one_or_none()

    if db_user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    if not verify_password(user.password, db_user.password):
        raise HTTPException(status_code=401)

    token = create_access_token({"user_id": db_user.id})

    return {"access_token": token}

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    token = credentials.credentials

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")

        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")

        return user_id

    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(HTTPBearer(auto_error=False))
):
    if credentials is None:
        return None

    token = credentials.credentials

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("user_id")
    except:
        return None

security = HTTPBearer()


@app.post("/links/shorten", tags=["Short_links"])
async def links_short(
    request: Request,
    user_id: int | None = Depends(get_optional_user),
    session: AsyncSession = Depends(get_db)

):
    """
    Создание короткой уникальной ссылки
    """
    try:
        if request.alias is None:
            short_code = await create_unique_code(session)
        else:
            result = await session.execute(
                select(Links).where(Links.short_links == request.alias)
            )
            existing = result.scalar_one_or_none()
            if existing:
                raise HTTPException(status_code=400, detail="Alias already exists")
            short_code = request.alias

        expires_at = datetime.utcnow() + timedelta(minutes=request.expires_in)

        link = Links(
            user_id=user_id,
            links=request.links,
            short_links=short_code,
            expires_at=expires_at)

        session.add(link)
        await session.commit()

        asyncio.create_task(check_links_activity(short_code, request.expires_in * 60))

        return {
            "short_link": link.short_links
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/links/search")
async def searcht_link(URL: str, user_id: int = Depends(get_current_user), session: AsyncSession = Depends(get_db)):
    """
    Поиск ссылки по оригинальному URL
    """
    result = await session.execute(select(Links).where(Links.links == URL, Links.user_id == user_id))
    link = result.scalar_one_or_none()
    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")

    await session.commit()

    return {
        "user_id": user_id,
        "original_url": link.links,
        "short_link": link.short_links
    }

@app.get("/stats")
async def searcht_link(short_code: str, user_id: int = Depends(get_current_user), session: AsyncSession = Depends(get_db)):
    """
    Поиск ссылки по оригинальному URL
    """
    result = await session.execute(select(Links).where(Links.short_links == short_code, Links.user_id == user_id))
    link = result.scalar_one_or_none()
    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")

    await session.commit()


    return {
        "original_url": link.links,
        "created_at": link.created_at,
        "click_count": link.click_count,
        "last_used": link.last_used
    }


@app.get("/{short_code}")
async def redirect_link(short_code: str, session: AsyncSession = Depends(get_db)):
    """
    Редирект на оригинальную ссылку по короткой
    """
    result = await session.execute(select(Links).where(Links.short_links == short_code))
    link = result.scalar_one_or_none()
    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")
    link.click_count += 1
    link.last_used = datetime.utcnow()

    await session.commit()

    return RedirectResponse(link.links)


@app.delete("/{short_code}")
async def delete_link(
    short_code: str,
    user_id: int = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):
    result = await session.execute(select(Links).where(Links.short_links == short_code))
    link = result.scalar_one_or_none()

    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")

    if link.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not allowed")

    await session.delete(link)
    await session.commit()

    return {"message": "Link deleted"}


@app.put("/{short_code}")
async def reload_link(
    short_code: str,
    user_id: int = Depends(get_current_user),
    session: AsyncSession = Depends(get_db)
):

    result = await session.execute(select(Links).where(Links.short_links == short_code))
    link = result.scalar_one_or_none()

    if link is None:
        raise HTTPException(status_code=404, detail="Link not found")

    if link.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not allowed")

    new_short_code = await create_unique_code(session)
    link.short_links = new_short_code
    await session.commit()

    return {"short_link": f"http://localhost:8000/{link.short_links}"}



