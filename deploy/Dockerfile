# One image for the whole cloud service (docs/DEPLOY.md): connectord (the hub, and the server's own connector
# when it holds keys), the Python API and reader, and the app built for the web. Build from the repository root:
#   docker build -f deploy/Dockerfile -t soloyolo .

FROM golang:1.26-bookworm AS connectord
WORKDIR /src/connectord
COPY connectord/go.mod connectord/go.sum ./
RUN go mod download
COPY connectord/ ./
ARG VERSION=dev
RUN CGO_ENABLED=0 go build -trimpath -ldflags "-s -w -X main.Version=${VERSION}" -o /out/connectord ./cmd/connectord

FROM node:22-bookworm AS app
ENV EXPO_NO_TELEMETRY=1
WORKDIR /src
COPY package.json package-lock.json ./
COPY mobile/package.json mobile/
COPY packages/ packages/
RUN npm ci --no-audit --no-fund
COPY mobile/ mobile/
RUN cd mobile && npx expo export --platform web --output-dir dist-web \
 && python3 scripts/single-html.py dist-web dist-web/app.html

FROM python:3.12-slim-bookworm
RUN useradd --system --uid 10001 --home-dir /srv/soloyolo --no-create-home soloyolo \
 && mkdir -p /srv/soloyolo/users && chown -R soloyolo:soloyolo /srv/soloyolo && chmod 700 /srv/soloyolo
WORKDIR /app
COPY spike/requirements.txt spike/requirements.txt
RUN pip install --no-cache-dir -r spike/requirements.txt
COPY spike/ spike/
# spike/store.py reads the schema from where it sits in the repository
COPY connectord/internal/store/core.sql connectord/internal/store/core.sql
COPY --from=connectord /out/connectord /usr/local/bin/connectord
COPY --from=app /src/mobile/dist-web/app.html mobile/dist-web/app.html
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    SOLOYOLO_CLOUD_ROOT=/srv/soloyolo SOLOYOLO_CONNECTORD=/usr/local/bin/connectord
USER soloyolo
VOLUME /srv/soloyolo
EXPOSE 8765 8766
CMD ["python", "-m", "spike", "cloud", "serve", "--bind", "0.0.0.0"]
