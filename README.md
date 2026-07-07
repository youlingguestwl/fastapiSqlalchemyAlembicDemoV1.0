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

 - 启动方式A

```shell
cd app/
```


````shell
uvicorn main:app --host 0.0.0.0 --port 9000 --reload
````

 - 启动方式B


``` 
[注意]：

1.相关*.py文件引用项目自定义模块(python)包的地方,全部修改为“app.xxx.xxx”
2.启动项目时，core/config.py文件中，修改为：
```

```python
env_file=".env"
```

启动命令：

````shell
uvicorn app.main:app --host 0.0.0.0 --port 9000 --reload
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

## Docker部署

- 更新requirements.txt文件，命令同上【生成requirements.txt文件】章节

- 创建Dockerfile文件

```dockerfile
# 使用轻量级 Python 基础镜像
FROM python:3.10-slim

# 设置工作目录
WORKDIR /code

# 复制依赖文件并安装
# 先复制 requirements.txt 可以利用 Docker 缓存层，只有当依赖变化时才重新安装
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade -r requirements.txt

# 复制应用程序代码
COPY . .

# 暴露端口
EXPOSE 8000

# 启动命令
# 注意：如果是异步 SQLAlchemy (asyncpg/aiomysql)，确保 uvicorn 使用 workers=1 或者处理好并发
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- 创建.dockerignore文件(排除不必要的文件，加速构建并减小上下文大小)

```dockerignore
__pycache__
.git
.venv
.env
tests
alembic.ini
```

- Docker build项目

```shell
docker build -t demo-backend:1.0 .
```

- 查看docker网络

```shell
docker network ls
```

- 查看docker网络有哪些容器

````shell
docker network inspect 网络编号/网络名称
````

- 创建自己的桥接网络

```shell
docker network create some-network
```

- 把容器的some-sql挂到自己的桥接网络上

````shell
docker network connect some-network some-mysql
````

- Docker run项目

````shell
docker run -d   --name demo-backend   --network some-network   -p 8000:8000   \
-e DATABASE_URL="mysql+pymysql://test:123456@some-mysql:3306/test?charset=utf8mb4"   \
-e SECRET_KEY="change-this-secret-key-to-a-long-random-string"  \
 -e ALGORITHM="HS256"   -e ACCESS_TOKEN_EXPIRE_MINUTES="60"   demo-backend:1.0
````

- 测试

````shell
curl -X POST "http://127.0.0.1:8000/users/login"  -H "Content-Type: application/json" -d '{"username": "youling", "password": "123456"}'
````


- 创建docker-compose.yml文件

````
services:

  backend:
    image: demo-backend:1.0
    container_name: demo-backend
    environment:
      DATABASE_URL: mysql+pymysql://test:123456@some-mysql:3306/test?charset=utf8mb4
      SECRET_KEY: change-this-secret-key-to-a-long-random-string
      ALGORITHM: HS256
      ACCESS_TOKEN_EXPIRE_MINUTES: 60
    ports:
      - "8000:8000"
    networks:
      - some-network
    restart: always

  frontend:
    image: demo-frontend:1.0
    container_name: demo-frontend
    depends_on:
      - backend
    ports:
      - "80:80"
    networks:
      - some-network
    restart: always
    
  java-backend:
    image: dspringboot4_jdk21_python_integration_demo-backend:1.0
    container_name: my-spring-app
    ports:
      - "9080:9080"
    environment:
      - SERVER_PORT=9080
    networks:
      - some-network
    restart: always
    
networks:
  some-network:
    external: true
````

然后运行

在运行之前

【注意】：

先手工停掉并删除demo-frontend(前端)和demo-backend(后端)容器服务
```shell
docker container stop 容器编号
```

```shell
docker container rm 容器编号
```

运行：

```shell
docker compose up -d
```

停止：

```shell
docker compose down
```

【 常见问题排查】

````
‌找不到 Dockerfile‌：确保你在包含 Dockerfile 的目录下运行命令，或者使用 -f 指定路径，如 docker build -t app -f ./docker/Dockerfile .。
‌依赖安装失败‌：检查 requirements.txt 中的包名和版本是否正确，特别是数据库驱动（如 pymysql, psycopg2, aiomysql 等）是否与你的 SQLAlchemy 配置匹配。
【docker logs 容器编号】#查看日志
````