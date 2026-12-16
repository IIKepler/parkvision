FROM node:22-bookworm-slim AS browser-runtime
WORKDIR /build
COPY operations/browser-ort/package*.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund && mkdir /ort && \
    cp node_modules/onnxruntime-web/dist/ort.webgpu.min.mjs \
       node_modules/onnxruntime-web/dist/ort-wasm-simd-threaded.asyncify.* /ort/

FROM python:3.12.13-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN groupadd --gid 10001 parkvision && useradd --uid 10001 --gid parkvision --create-home parkvision
COPY --chown=parkvision:parkvision . .
COPY --from=browser-runtime /ort/ /app/operations/browser-ort/node_modules/onnxruntime-web/dist/
RUN mkdir -p /app/runtime/evidence /app/staticfiles && chown -R parkvision:parkvision /app/runtime /app/staticfiles
USER parkvision
EXPOSE 8443
CMD ["sh", "docker/start.sh"]
