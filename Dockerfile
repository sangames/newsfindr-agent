FROM python:3.13-slim
WORKDIR /app
COPY pyproject.toml app.py ./
COPY src ./src
RUN pip install --no-cache-dir . && useradd --create-home app
USER app
ENV NEWSFINDR_DB=/home/app/readers.db
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
