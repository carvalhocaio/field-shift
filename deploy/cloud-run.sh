#!/usr/bin/env bash
# Deploys the map page and the conversation to Cloud Run (make deploy).
#
# The service is private: only accounts with roles/run.invoker reach it, through
# `make nuvem` (gcloud run services proxy). The Gemini key and the Earthdata
# token go from .env to Secret Manager through a pipe, never printed, and reach
# the service as environment variables.
#
# Settings (environment or .env): GOOGLE_CLOUD_PROJECT (else the gcloud
# project), FIELD_SHIFT_REGION (southamerica-east1), FIELD_SHIFT_SERVICE
# (field-shift), FIELD_SHIFT_MODEL.
set -euo pipefail
cd "$(dirname "$0")/.."

env_value() {  # the value of a key in .env, without printing it to the terminal
  uv run --quiet python -c \
    'import sys; from dotenv import dotenv_values; sys.stdout.write(dotenv_values(".env").get(sys.argv[1]) or "")' \
    "$1"
}

project="${GOOGLE_CLOUD_PROJECT:-$(env_value GOOGLE_CLOUD_PROJECT)}"
project="${project:-$(gcloud config get-value project 2>/dev/null)}"
region="${FIELD_SHIFT_REGION:-southamerica-east1}"
service="${FIELD_SHIFT_SERVICE:-field-shift}"
model="${FIELD_SHIFT_MODEL:-$(env_value FIELD_SHIFT_MODEL)}"
account="${service}-run@${project}.iam.gserviceaccount.com"
builder="${service}-build@${project}.iam.gserviceaccount.com"

if [[ -z "$project" ]]; then
  echo "Sem projeto: defina GOOGLE_CLOUD_PROJECT ou rode gcloud config set project." >&2
  exit 1
fi
if [[ -z "$(env_value GOOGLE_API_KEY)" ]]; then
  echo "Falta GOOGLE_API_KEY no .env." >&2
  exit 1
fi
echo "Projeto $project, região $region, serviço $service"

gcloud services enable --project "$project" \
  run.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com secretmanager.googleapis.com

if ! gcloud iam service-accounts describe "$account" --project "$project" >/dev/null 2>&1; then
  gcloud iam service-accounts create "${service}-run" --project "$project" \
    --display-name "Field Shift no Cloud Run"
fi

# Cloud Build's default account has no permissions in new projects: the image
# is built by an account of its own, with only the builder role.
if ! gcloud iam service-accounts describe "$builder" --project "$project" >/dev/null 2>&1; then
  gcloud iam service-accounts create "${service}-build" --project "$project" \
    --display-name "Field Shift: build no Cloud Build"
fi
gcloud projects add-iam-policy-binding "$project" \
  --member "serviceAccount:$builder" --role roles/cloudbuild.builds.builder \
  --condition None >/dev/null

secrets=()
store_secret() {  # store_secret ENV_KEY SECRET_NAME: a new version only when it changed
  local key="$1" name="$2"
  if [[ -z "$(env_value "$key")" ]]; then
    echo "$key não está no .env: o serviço segue sem ele."
    return
  fi
  if ! gcloud secrets describe "$name" --project "$project" >/dev/null 2>&1; then
    gcloud secrets create "$name" --project "$project" --replication-policy automatic
  fi
  if ! cmp -s <(env_value "$key") \
      <(gcloud secrets versions access latest --secret "$name" --project "$project" 2>/dev/null); then
    env_value "$key" | gcloud secrets versions add "$name" --project "$project" --data-file=-
  else
    echo "$name já está atualizado."
  fi
  gcloud secrets add-iam-policy-binding "$name" --project "$project" \
    --member "serviceAccount:$account" --role roles/secretmanager.secretAccessor >/dev/null
  secrets+=("$key=$name:latest")
}
store_secret GOOGLE_API_KEY "${service}-google-api-key"
store_secret EARTHDATA_TOKEN "${service}-earthdata-token"

env_vars="FIELD_SHIFT_DATA_MODE=live"
[[ -n "$model" ]] && env_vars+=",FIELD_SHIFT_MODEL=$model"

# One instance: conversations live in that instance's SQLite and the NASA
# cache on its disk, so a second instance would not see them.
gcloud run deploy "$service" --project "$project" --region "$region" \
  --source . \
  --build-service-account "projects/$project/serviceAccounts/$builder" \
  --service-account "$account" \
  --no-allow-unauthenticated \
  --set-secrets "$(IFS=,; echo "${secrets[*]}")" \
  --set-env-vars "$env_vars" \
  --memory 2Gi --cpu 1 --timeout 900 \
  --concurrency 10 --min-instances 0 --max-instances 1

echo
echo "Pronto. Para abrir: make nuvem (túnel autenticado em http://127.0.0.1:8765)."
