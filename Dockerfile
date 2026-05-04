FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# The command will be overridden by docker-compose for each service
CMD ["python", "--version"]
