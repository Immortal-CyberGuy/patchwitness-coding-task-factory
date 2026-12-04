FROM python:3.12-bookworm@sha256:5f0cc9bc924d72614831d2b1575de5d7c4114609a0d42ca60dfc2f0abca10dd6
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY click.pack /tmp/click.pack
RUN git init -q && git index-pack --stdin < /tmp/click.pack && echo cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 > .git/shallow && git checkout -q --detach cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 && rm /tmp/click.pack
RUN python -m pip install --no-cache-dir pytest==9.0.2 iniconfig==2.3.0 packaging==26.0 pluggy==1.6.0 pygments==2.20.0 flit_core==3.12.0 && python -m pip install --no-build-isolation --no-deps -e .
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources && apt-get update && apt-get install -y --no-install-recommends less=590-2.1~deb12u2 && rm -rf /var/lib/apt/lists/*
ENV PYTHONPATH=/app/src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
