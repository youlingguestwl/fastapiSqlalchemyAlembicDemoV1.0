from fastapi import Depends, HTTPException, APIRouter
from sqlalchemy.orm import Session
from starlette import status

from app.crud.user import get_user_by_username, get_user_by_email, create_user, authenticate_user
from app.db.session import get_db
from app.schemas.user import LoginFrom, UserResponse, UserCreate, LoginResponse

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
