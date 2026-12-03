# Construire depuis la racine du dépôt (le serveur lit content/exhibits.json) :
#   docker build -f defis/mcp/Dockerfile -t musee-mcp .
#   docker run -p 3000:3000 -v musee-mcp-data:/app/defis/mcp/data musee-mcp
FROM node:24-alpine
WORKDIR /app
COPY defis/mcp/package*.json defis/mcp/
RUN cd defis/mcp && npm ci --omit=dev
COPY content/exhibits.json content/
COPY defis/mcp/server.js defis/mcp/
RUN mkdir -p defis/mcp/data && chown node defis/mcp/data
ENV PORT=3000
EXPOSE 3000
USER node
CMD ["node", "defis/mcp/server.js"]
