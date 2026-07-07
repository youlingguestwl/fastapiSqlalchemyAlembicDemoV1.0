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