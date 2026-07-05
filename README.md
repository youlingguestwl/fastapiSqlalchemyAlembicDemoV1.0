# fastapi+sqlalchemy+alembic 注册和登录功能

## 建立mysql链接

## 代码准备

### 1.创建.gitignore文件

```
.idea
.venv
alembic.ini
/alembic
```

### 2.通过终端安装包

```shell
pip install fastapi uvicorn sqlalchemy alembic pymysql pydantic-settings
```

### 3.pip升级

- [console] 提示：
```
[notice] A new release of pip is available: 25.1.1 -> 26.1.2<br>
[notice] To update, run: pip install --upgrade pip
```

````shell
pip install --upgrade pipcd 
````

### 4.创建.env文件
````
DATABASE_URL=mysql+pymysql://test:123456@localhost:3306/test
SECRET_KEY=09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
````

### 5.创建core/config.py

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
    )

settings = Settings()
print(settings)
```

### 6.创建db/base.py

```python
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
```

### 7.创建db/session.py

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from core.config import settings

engine = create_engine(
    settings.database_url,
    echo=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

```

### 8.创建models/user.py
```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func

from app.db.base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # def __repr__(self):
    #     return f"User(id={self.id}, username={self.username}, password={self.password}, email={self.email}, is_active={self.is_active}, created_at={self.created_at}, updated_at={self.updated_at})"

```

### 9.创建schemas/user.py

````python
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=3, max_length=100)

class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class LoginFrom(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    message: str
    user: UserResponse | None
````

### 10.创建crud/user.py
 - 如果本地测试，打开代码【if __name__ == '__main__': …… 等注释】

```python
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.securiy import get_password_hash, verify_password
from models.user import User


def get_user_by_username(db: Session, username: str):
    stmt = select(User).where(User.username == username)
    return db.execute(stmt).scalar()


def get_user_by_username_password(db: Session, username: str, password: str):
    stmt = select(User).where(
        User.username == username, User.password == password,
    )
    return db.execute(stmt).scalar()


def get_user_by_email(db: Session, email: str):
    stmt = select(User).where(User.email == email)
    return db.execute(stmt).scalar()


def create_user(db: Session, username: str, email: str, password: str):
    db_user = User(username=username, email=email, password=get_password_hash(password))

    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return db_user


def authenticate_user(db: Session, username: str, password: str):
    db_user = get_user_by_username(db, username)
    if not db_user:
        return None

    if not verify_password(password, db_user.password):
        return None

    return db_user


# if __name__ == '__main__':
#     from db.session import get_db
#
#     db = next(get_db())
#     # print(type(db))
#     create_user(db, username='tom', email='tom@qq.com', password='1')
#
#     print("--->", get_user_by_username(db, username='tom'))
#     print("--->", get_user_by_email(db, email='tom@qq.com'))
#     print("--->", get_user_by_username_password(db, username='tom', password='1'))
```

### 11.创建api/user.py

```python
from fastapi import Depends, HTTPException, APIRouter
from sqlalchemy.orm import Session
from starlette import status

from crud.user import get_user_by_username, get_user_by_email, create_user, authenticate_user
from db.session import get_db
from schemas.user import LoginFrom, UserResponse, UserCreate, LoginResponse

# 创建用户路由分组
router = APIRouter(prefix="/users", tags=["用户"])


# 注册接口
@router.post("/register", response_model=UserResponse)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    # 检查用户名是否已存在
    db_user = get_user_by_username(db, username=user_in.username)
    print(db_user)
    if db_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户名已注册")

    # 检查邮箱是否已存在
    db_user = get_user_by_email(db, email=user_in.email)
    if db_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="邮箱已注册")

    return create_user(db=db, username=user_in.username, email=user_in.email, password=user_in.password)


# 登录接口
@router.post("/login", response_model=LoginResponse)
def login(form_data: LoginFrom, db: Session = Depends(get_db)):
    db_user = authenticate_user(db, form_data.username, form_data.password)
    if not db_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
        # return {"message": "用户名或密码错误", "user": db_user}
    else:
        return {"message": "登录成功", "user": db_user}
```

### 12.创建main.py

```python
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from api.user import router as user_router

app = FastAPI()
#
# 配置跨域，允许前端访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境改为前端具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 把 router 挂载到 app 上
app.include_router(user_router)


@app.get("/")
def root():
    return {"message": "Hello World"}
```

## 环境准备

### 1.初始化 Alembic

```shell
alembic init alembic
```

### 2.修改 alembic.ini 中的数据库连接
- 找到关键字“sqlalchemy.url =”
````
sqlalchemy.url = mysql+pymysql://test:123456@localhost:3306/test
````

### 3.编辑 alembic/env.py，导入你的 Base 元数据

````
from app.db.base import Base
from app.models.user import User
target_metadata = Base.metadata
````

### 4.生成并执行迁移

```shell
alembic revision --autogenerate -m "init users table"
```

```shell
alembic upgrade head
```

## 启动项目

```shell
cd app/
```


````shell
uvicorn main:app --host 0.0.0.0 --port 9000 --reload
````

 -  Swagger UI 界面
```
http://localhost:9000/docs/
```

## 生成requirements.txt文件

```shell
python -m pip freeze > requirements.txt
```


## 【注意】
 - 启动项目时，core/config.py文件中，修改为：
```
env_file="../.env"
```

 - 本地代码测试时，修改为：
```
env_file="../../.env"
```

 - 如果schemas/user.py，修改为：
```python
from pydantic import BaseModel, EmailStr
from datetime import datetime

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    username: str
    email: EmailStr
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class LoginFrom(BaseModel):
    username: str
    password: str

class LoginResponse(BaseModel):
    message: str
    user: UserResponse | None
```
遇到console这种报错时：
```
ImportError: email-validator is not installed, run `pip install 'pydantic[email]'`
```
需要安装包：
```shell
pip install email-validator 或者 pip install 'pydantic[email]'
```

## 测试

```shell
curl -XGET "http://localhost:9000/"
```

 - 注册功能测试：

```shell
curl -X POST "http://127.0.0.1:9000/users/register"   -H "Content-Type: application/json"   -d '{
    "username": "tom",
    "email": "tom@example.com",
    "password": "123456"
  }'
```

 - 登录功能测试：

```shell
curl -X POST "http://127.0.0.1:9000/users/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "tom",
    "password": "123456"
  }'
```


## 登录密码密文功能

 - 安装相关包

```shell
pip install "pwdlib[argon2]"
```

 - 添加app/core/securiy.py

```python
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()

def get_password_hash(password: str) -> str:
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)
```