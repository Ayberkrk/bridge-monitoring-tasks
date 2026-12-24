FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
RUN pip install --no-cache-dir numpy==2.5.5 scipy==1.18.1
WORKDIR /app
COPY data/ /app/data/
RUN mkdir -p /app/output
