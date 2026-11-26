#1. use an official python base image
FROM python:3.12-slim

#2. setup a working directory inside the container
WORKDIR /app

#3. prevent python from creating bytecode fiels
ENV PYTHONDONTWRITEBYTECODE=1

#4. display python logs immediately
ENV PYTHONUNBUFFERED=1

#5.copy requirements.txt
COPY requirements.txt .

#6. Install python dependencies
RUN pip install --no-cache-dir -r requirements.txt

#7. copy application source code
COPY . .

#8.Expose application port
EXPOSE 8000

#9. Start Fastapi using Uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]