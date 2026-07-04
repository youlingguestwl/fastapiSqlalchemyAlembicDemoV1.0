from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from starlette.middleware.cors import CORSMiddleware
from crud import user
from db.session import get_db
from schemas.user import LoginFrom, UserResponse, UserCreate, LoginResponse

app = FastAPI()

# 配置跨域，允许前端访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境改为前端具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 注册接口
@app.post("/register", response_model=UserResponse)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    # 检查用户名是否已存在
    db_user = user.get_user_by_username(db, username=user_in.username)
    if db_user:
        raise HTTPException(status_code=400, detail="用户名已注册")

    # 检查邮箱是否已存在
    db_user = user.get_user_by_email(db, email=user_in.email)
    if db_user:
        raise HTTPException(status_code=400, detail="邮箱已注册")

    return user.create_user(db=db, username=user_in.username, email=user_in.email, password=user_in.password)


# 登录接口
@app.post("/login", response_model=LoginResponse)
def login(form_data: LoginFrom, db: Session = Depends(get_db)):
    print(form_data)
    db_user = user.authenticate_user(db, form_data.username, form_data.password)
    print(db_user)
    if not db_user:
        raise HTTPException(
            status_code=400,
            detail="用户名或密码错误",
        )
        # return {"message": "用户名或密码错误", "user": db_user}
    else:
        return {"message": "已登录", "user": db_user}
