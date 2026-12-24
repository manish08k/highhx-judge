FROM node:22-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ libc6-dev default-jdk-headless golang-go rustc python3 util-linux \
    && rm -rf /var/lib/apt/lists/*
COPY runner.py /opt/runner.py
ENTRYPOINT ["python3", "-I", "/opt/runner.py"]
