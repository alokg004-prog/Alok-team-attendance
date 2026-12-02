FROM python:3.10-slim
WORKDIR /app
RUN pip install flask
COPY app.py /app/
CMD ["python3", "app.py"]
