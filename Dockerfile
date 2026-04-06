FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir     streamlit==1.32.0     pandas==2.2.1     plotly==5.20.0

COPY dashboard/ /app/

EXPOSE 8507

CMD ["streamlit", "run", "app.py", "--server.port=8507", "--server.address=0.0.0.0", "--server.headless=true"]
