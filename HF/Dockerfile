# G0DM0D3 Research Preview API
# Build from the HF/ directory: docker build -t g0dm0d3-api .
FROM node:20-slim

# curl is required by the container health check.
RUN apt-get update \
  && apt-get install -y --no-install-recommends curl \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm ci --omit=dev 2>/dev/null || npm install --omit=dev
COPY api/ ./api/
COPY src/lib/ ./src/lib/
COPY src/stm/ ./src/stm/
RUN addgroup --system app && adduser --system --ingroup app app
ENV PORT=7860
EXPOSE 7860
USER app
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s \
  CMD curl -f http://localhost:7860/v1/health || exit 1
CMD ["npx", "tsx", "api/server.ts"]
