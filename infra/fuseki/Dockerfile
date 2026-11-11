# syntax=docker/dockerfile:1
FROM python:3.12-slim AS download
WORKDIR /download
# Apache distribution pinned by version and the official SHA-512 checksum.
RUN --mount=type=secret,id=proxy_ca \
    if [ -f /run/secrets/proxy_ca ]; then export SSL_CERT_FILE=/run/secrets/proxy_ca; fi; \
    python - <<'PY'
import hashlib
import tarfile
import urllib.request
from pathlib import Path
url = 'https://archive.apache.org/dist/jena/binaries/apache-jena-fuseki-5.3.0.tar.gz'
expected = '5204eefefb921ec029346139f5cb768fe298c816c8642ab590c9bdcee4f24cfacfb15c4266f7acf020d0d5232eea909e4af876f1d5162231ea4b8f8fe0feb3cf'
with urllib.request.urlopen(url, timeout=120) as response:
    archive = response.read()
if hashlib.sha512(archive).hexdigest() != expected:
    raise SystemExit('Fuseki SHA-512 checksum mismatch')
Path('fuseki.tar.gz').write_bytes(archive)
with tarfile.open('fuseki.tar.gz') as package:
    package.extractall('unpacked', filter='data')
PY

FROM eclipse-temurin:21-jre-jammy
WORKDIR /opt/fuseki
COPY --from=download /download/unpacked/apache-jena-fuseki-5.3.0/ ./
COPY --chmod=755 healthcheck.sh /opt/fuseki/healthcheck.sh
ENV FUSEKI_BASE=/fuseki JAVA_TOOL_OPTIONS="-Xmx512m"
RUN groupadd --gid 10001 fuseki && useradd --uid 10001 --gid 10001 fuseki \
    && mkdir -p /fuseki/databases/portfolio && chown -R fuseki:fuseki /fuseki \
    && chmod -R a+rX /opt/fuseki
USER fuseki
EXPOSE 3030
ENTRYPOINT ["java", "-jar", "/opt/fuseki/fuseki-server.jar"]
CMD ["--ping", "--tdb2", "--loc=/fuseki/databases/portfolio", "--update", "/portfolio"]
