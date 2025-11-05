#!/bin/sh
source .venv/bin/activate
# Use port 8080 as a fallback if the PORT environment variable is not set.
python -u -m flask --app main --debug run -p ${PORT:-8080}
