FROM python:3.11-slim
WORKDIR /app
RUN pip install redis -i https://mirrors.aliyun.com/pypi/simple/
COPY main.py .
CMD ["python", "main.py"]