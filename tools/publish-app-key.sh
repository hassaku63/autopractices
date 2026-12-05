#!/usr/bin/env bash
# Register the publishing GitHub App in the `publish` environment of hassaku63/autopractices (#164).
# Usage: bash tools/publish-app-key.sh [path/to/<app-slug>.<date>.private-key.pem]
# Without an argument, the newest *.private-key.pem in ~/Downloads or ~/Desktop is used.
set -euo pipefail
# Print gh output directly instead of opening a pager.
export GH_PAGER=cat PAGER=cat

REPO="hassaku63/autopractices"
ENV_NAME="publish"
PEM="${1:-}"

if [ -z "$PEM" ]; then
  PEM="$(find "$HOME/Downloads" "$HOME/Desktop" -maxdepth 1 -name '*.private-key.pem' -print 2>/dev/null \
    | while IFS= read -r f; do printf '%s\t%s\n' "$(stat -f %m "$f")" "$f"; done \
    | sort -rn | head -n 1 | cut -f2-)"
fi
if [ -z "$PEM" ] || [ ! -f "$PEM" ]; then
  echo "private key (.pem) not found; pass its path: bash $0 /path/to/key.pem" >&2
  exit 1
fi

# GitHub names the key file <app-slug>.<date>.private-key.pem.
SLUG="$(basename "$PEM")"
SLUG="${SLUG%%.*}"
CLIENT_ID="${CLIENT_ID:-}"
if [ -z "$CLIENT_ID" ]; then
  # On an error gh prints the response body to stdout, so keep the output only when the call succeeds.
  if found="$(gh api "/apps/$SLUG" --jq .client_id 2>/dev/null)"; then
    CLIENT_ID="$found"
  fi
fi
if [ -z "$CLIENT_ID" ]; then
  printf "Client ID of app '%s' (Settings > Developer settings > GitHub Apps > Edit > About): " "$SLUG"
  read -r CLIENT_ID
fi

# Prove that the key and the client ID belong to one app, owned by hassaku63 and installed on the repository.
# A short-lived JWT (10 minutes) is built in memory and sent only to api.github.com.
b64url() { openssl base64 -A | tr '+/' '-_' | tr -d '='; }
NOW="$(date +%s)"
JWT_HEADER="$(printf '{"alg":"RS256","typ":"JWT"}' | b64url)"
JWT_PAYLOAD="$(printf '{"iat":%d,"exp":%d,"iss":"%s"}' "$((NOW - 60))" "$((NOW + 540))" "$CLIENT_ID" | b64url)"
JWT_SIG="$(printf '%s.%s' "$JWT_HEADER" "$JWT_PAYLOAD" | openssl dgst -sha256 -sign "$PEM" -binary | b64url)"
JWT="$JWT_HEADER.$JWT_PAYLOAD.$JWT_SIG"
api_as_app() {
  curl -fsS -H "Authorization: Bearer $JWT" -H "Accept: application/vnd.github+json" "https://api.github.com$1"
}
if ! APP_JSON="$(api_as_app /app)"; then
  echo "the key and the client ID do not belong to one app; check the Client ID" >&2
  exit 1
fi
APP_OWNER="$(printf '%s' "$APP_JSON" | jq -r .owner.login)"
SLUG="$(printf '%s' "$APP_JSON" | jq -r .slug)"
if [ "$APP_OWNER" != "hassaku63" ]; then
  echo "app '$SLUG' is owned by '$APP_OWNER', not hassaku63; stopping" >&2
  exit 1
fi
if ! api_as_app "/repos/$REPO/installation" >/dev/null; then
  echo "app '$SLUG' is not installed on $REPO; install it first (app settings > Install App)" >&2
  exit 1
fi
echo "permissions: $(printf '%s' "$APP_JSON" | jq -c .permissions)"
unset JWT JWT_SIG

# Show the key type from its public half only (no private material is printed).
KEY_TYPE="$(openssl pkey -in "$PEM" -pubout | openssl pkey -pubin -noout -text | head -n 1)"
echo "app: $SLUG"
echo "client id: $CLIENT_ID"
echo "key file: $PEM ($KEY_TYPE)"

gh api -X PUT "repos/$REPO/environments/$ENV_NAME" \
  -F 'deployment_branch_policy[protected_branches]=false' \
  -F 'deployment_branch_policy[custom_branch_policies]=true' >/dev/null
if ! gh api "repos/$REPO/environments/$ENV_NAME/deployment-branch-policies" --jq '.branch_policies[].name' | grep -qx main; then
  gh api -X POST "repos/$REPO/environments/$ENV_NAME/deployment-branch-policies" -f name=main -f type=branch >/dev/null
fi
gh variable set PUBLISH_APP_CLIENT_ID --env "$ENV_NAME" -R "$REPO" --body "$CLIENT_ID"
gh secret set PUBLISH_APP_PRIVATE_KEY --env "$ENV_NAME" -R "$REPO" < "$PEM"
# The monthly health report opens a rotation issue 180 days after this date.
gh variable set PUBLISH_APP_KEY_SET_AT -R "$REPO" --body "$(date +%Y-%m-%d)"

echo "--- check"
gh api "repos/$REPO/environments/$ENV_NAME" --jq '{name, deployment_branch_policy}'
gh api "repos/$REPO/environments/$ENV_NAME/deployment-branch-policies" --jq '.branch_policies[] | {name, type}'
gh variable list --env "$ENV_NAME" -R "$REPO"
gh secret list --env "$ENV_NAME" -R "$REPO"
gh variable list -R "$REPO" | grep PUBLISH_APP_KEY_SET_AT

printf 'Delete the local key file %s now? [y/N] ' "$PEM"
read -r answer
if [ "$answer" = "y" ]; then
  rm "$PEM"
  echo "deleted"
else
  echo "kept; delete it yourself once the next publish works"
fi
