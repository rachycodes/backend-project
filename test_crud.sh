#!/bin/bash
BASE=http://127.0.0.1:5001

TOKEN=$(curl -s -X POST $BASE/auth/login -H "Content-Type: application/json" \
  -d '{"email":"plain@example.com","password":"supersecret123"}' | jq -r .token)
[ "$TOKEN" = "null" ] && { echo "Login failed"; exit 1; }

req() {  # req METHOD PATH [JSON]
  curl -s -w "\n  -> HTTP %{http_code}\n" -X "$1" "$BASE$2" \
    -H "Content-Type: application/json" -H "Authorization: Bearer $TOKEN" ${3:+-d "$3"}
}

echo "== CREATE (expect 201)"
DREAM_ID=$(curl -s -X POST $BASE/dreams -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"title":"CRUD demo","description":"created via API","category":"test","latitude":45.5,"longitude":-122.6}' | jq -r .id)
echo "Created dream id: $DREAM_ID"

echo; echo "== READ one (expect 200)"
req GET /dreams/$DREAM_ID

echo; echo "== READ list (expect 200, dream is in items)"
curl -s $BASE/dreams -H "Authorization: Bearer $TOKEN" \
  | jq '{total, ids: [.items[].id]}'

echo; echo "== UPDATE (expect 200, new title)"
req PATCH /dreams/$DREAM_ID '{"title":"CRUD demo (edited)"}'

echo; echo "== READ again (title should be the edited one)"
curl -s $BASE/dreams/$DREAM_ID -H "Authorization: Bearer $TOKEN" | jq -r .title

echo; echo "== DELETE (expect 200)"
req DELETE /dreams/$DREAM_ID

echo; echo "== READ after delete (expect 404)"
req GET /dreams/$DREAM_ID