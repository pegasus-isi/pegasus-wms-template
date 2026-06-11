# =============================================================================
# Dockerfile — {{cookiecutter.project_name}}
# Build:  docker build -t {{cookiecutter.container_registry}}/{{cookiecutter.container_image_name}}:{{cookiecutter.version}} -f Docker/Dockerfile .
# Push:   docker push  {{cookiecutter.container_registry}}/{{cookiecutter.container_image_name}}:{{cookiecutter.version}}
# =============================================================================

FROM python:{{cookiecutter.python_version}}-slim AS base

LABEL maintainer="{{cookiecutter.author_name}} <{{cookiecutter.author_email}}>"
LABEL version="{{cookiecutter.version}}"

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash gawk coreutils \
    && rm -rf /var/lib/apt/lists/*

# ── Build stage: install dependencies ─────────────────────────────────────────
FROM base AS builder
COPY Docker/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r /tmp/requirements.txt

# ── Final stage: lean runtime image ───────────────────────────────────────────
FROM base
COPY --from=builder /install /usr/local

WORKDIR /workflow
COPY bin/ /workflow/bin/
RUN chmod +x /workflow/bin/*

ENV PATH="/workflow/bin:$PATH"
CMD ["bash"]
