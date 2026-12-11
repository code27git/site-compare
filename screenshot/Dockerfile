# Official Playwright image: Python and a matching
# headless Chromium with all system dependencies and fonts preinstalled.
# The Python package itself must be installed at the same version as the image tag.
FROM mcr.microsoft.com/playwright/python:v1.66.0-noble

WORKDIR /app
RUN pip install --no-cache-dir playwright==1.66.0
COPY screenshot.py .

# Screenshots are written here; mount a host folder to collect them.
VOLUME ["/screenshots"]

ENTRYPOINT ["python", "/app/screenshot.py"]
CMD ["--help"]
