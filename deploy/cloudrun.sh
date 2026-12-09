#!/usr/bin/env bash
# Deploy the 8 FDE playgrounds (P1 to P8) to Cloud Run, straight from this repo. In Cloud Shell:
#   git clone https://github.com/aashaysocial27-maker/fde-projects-labs && bash fde-projects-labs/deploy/cloudrun.sh
# Only some:  ONLY="fde-p6 fde-p7" bash ...     Another region:  REGION=... bash ...
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
REGION="${REGION:-asia-south1}"
PROJECT="$(gcloud config get-value project 2>/dev/null || true)"
if [ -z "$PROJECT" ]; then
  PROJECT="$(gcloud projects list --format='value(projectId)' --limit=1)"
  gcloud config set project "$PROJECT"
fi
echo "Project $PROJECT, region $REGION"
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com

declare -A MOD=([fde]=fdelab.playground [fde-p2]=fdelab.p2.playground [fde-p3]=fdelab.p3.playground
  [fde-p4]=fdelab.p4.playground [fde-p5]=fdelab.p5.playground [fde-p6]=fdelab.p6.playground [fde-p7]=fdelab.p7.playground
  [fde-p8]=fdelab.p8.playground)
ALL="fde fde-p2 fde-p3 fde-p4 fde-p5 fde-p6 fde-p7 fde-p8"
BUILD="$HOME/aibl-fde-build"

for t in ${ONLY:-$ALL}; do
  echo; echo "== $t"
  d="$BUILD/$t"; rm -rf "$d"; mkdir -p "$d"
  cp -r "$REPO/fdelab" "$REPO/llmlab" "$d/"
  grep -v -i '^gradio' "$REPO/requirements.txt" > "$d/requirements.txt"
  cat > "$d/app.py" <<PY
import gradio as gr
from ${MOD[$t]} import CSS, build_ui
try:
    from llmlab.guide import HEAD
except ImportError:
    HEAD = None
build_ui().launch(css=CSS, theme=gr.themes.Soft(), ssr_mode=False, head=HEAD)
PY
  cat > "$d/Dockerfile" <<'DOCKER'
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt "gradio==6.33.0"
COPY . .
ENV GRADIO_SERVER_NAME=0.0.0.0 PYTHONUNBUFFERED=1 GRADIO_ANALYTICS_ENABLED=False
CMD ["sh", "-c", "GRADIO_SERVER_PORT=${PORT:-7860} exec python app.py"]
DOCKER
  printf '__pycache__/\n*.pyc\n.gradio/\n' > "$d/.dockerignore"
  gcloud run deploy "aibl-$t" --source "$d" --region "$REGION" --allow-unauthenticated \
    --memory 2Gi --cpu 1 --min-instances 0 --max-instances 2 --session-affinity --timeout 3600 --quiet
done

echo; echo "Playground URLs (send these to Claude):"
for t in ${ONLY:-$ALL}; do
  echo "$t $(gcloud run services describe "aibl-$t" --region "$REGION" --format 'value(status.url)')"
done
