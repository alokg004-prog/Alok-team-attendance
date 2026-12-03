FROM python:3.10-slim
WORKDIR /app
RUN pip install flask
COPY app.py /app/static/
CMD ["python3", "app.py"]
