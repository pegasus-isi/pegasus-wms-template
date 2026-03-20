# =============================================================================
# Dockerfile — {{cookiecutter.project_name}}
# Build:  docker build -t {{cookiecutter.docker_registry}}/{{cookiecutter.docker_image_name}}:{{cookiecutter.version}} -f Docker/Dockerfile .
# Push:   docker push  {{cookiecutter.docker_registry}}/{{cookiecutter.docker_image_name}}:{{cookiecutter.version}}
# =============================================================================

FROM python:{{cookiecutter.python_version}}-slim

LABEL maintainer="{{cookiecutter.author_name}} <{{cookiecutter.author_email}}>"
LABEL version="{{cookiecutter.version}}"

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash gawk coreutils \
    && rm -rf /var/lib/apt/lists/*

COPY Docker/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

WORKDIR /workflow
COPY bin/ /workflow/bin/
RUN chmod +x /workflow/bin/*

ENV PATH="/workflow/bin:$PATH"
CMD ["bash"]
