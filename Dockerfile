FROM python:3.14-slim

WORKDIR /app

COPY server.py .
COPY irc_commands/ irc_commands/

EXPOSE 6667

CMD ["python", "server.py"]
