FROM docker:29-cli AS docker-cli

FROM python:3.13-slim AS build
WORKDIR /src
COPY pyproject.toml README.md LICENSE ./
COPY src ./src
RUN pip wheel --no-cache-dir --wheel-dir /wheels .

FROM python:3.13-slim
COPY --from=docker-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=build /wheels /wheels
RUN pip install --no-cache-dir --no-index --find-links /wheels stackwarden \
    && rm -rf /wheels \
    && useradd --create-home --uid 10001 warden
USER warden
WORKDIR /home/warden
ENTRYPOINT ["stackwarden"]
CMD ["--help"]
