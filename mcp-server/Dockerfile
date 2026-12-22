# Stage 1: bundle the MCP Apps panel (single self-contained HTML)
FROM node:22-slim AS ui
WORKDIR /ui
COPY ui/package.json ./
RUN npm install --no-audit --no-fund
COPY ui/ ./
RUN npm run build

# Stage 2: Python MCP server
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py panels.py actions.py native.py ./
COPY --from=ui /ui/panel.html ui/panel.html
ENV PORT=8000
EXPOSE 8000
CMD ["python", "server.py"]
