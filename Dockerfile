FROM python:3.12-slim-bookworm
LABEL org.opencontainers.image.source="https://github.com/kashyaprishabh2004-source/SFX-skill"
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/sfx
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-local.txt -r requirements-speech.txt
COPY scripts/ scripts/
COPY assets/ assets/
COPY examples/ examples/
COPY SKILL.md README.md ./
ENV SFX_LIBRARY=/opt/sfx/assets/sfx_library
WORKDIR /work
ENTRYPOINT ["python", "/opt/sfx/scripts/cli.py"]
CMD ["--help"]

