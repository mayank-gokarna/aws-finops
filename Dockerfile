FROM python:3.12-slim AS build
WORKDIR /src
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir --prefix=/install .

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    FINOPS_PROVIDER=mock
COPY --from=build /install /usr/local
RUN useradd --create-home --uid 10001 finops
USER finops
WORKDIR /home/finops
ENTRYPOINT ["finops"]
CMD ["report"]
