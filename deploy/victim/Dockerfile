# Sample service for the game day. Standard library only.
FROM python:3.12-slim
RUN useradd --system --uid 10002 victim
WORKDIR /app
COPY deploy/victim/app.py .
USER 10002
ENV PORT=8080
EXPOSE 8080
CMD ["python", "app.py"]
