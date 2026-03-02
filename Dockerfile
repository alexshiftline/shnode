FROM python:3.10-slim

WORKDIR /app

COPY . /app

RUN pip install --no-cache-dir -r requirements.txt

ENV PYTHONPATH="/app/src"

EXPOSE 5000

CMD ["uvicorn", "src.shnode.app:app", "--host", "0.0.0.0", "--port", "5000"]