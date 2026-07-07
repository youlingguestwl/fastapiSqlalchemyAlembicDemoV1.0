from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from app.api.user import router as user_router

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
    return {"message": "FastAPI Auth Demo is running"}
