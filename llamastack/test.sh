TOKEN=$(curl -X POST localhost:3000/token | jq -r .token)

#curl --silent -X POST --header "Authorization: Bearer $TOKEN" localhost:8321/v1/openai/v1/responses -d '{
#   "model": "gpt-4",
#    "input": "Tell me a three sentence bedtime story about a unicorn."
#}'


curl --silent --header "Authorization: Bearer $TOKEN" localhost:8321/v1/models
curl -X POST --silent --header "Authorization: Bearer $TOKEN" --header "Content-Type: application/json" localhost:8321/v1/models -d '{"model_id": "gpt-4o", "provider_id": "openai", "provider_model_id": "gpt-4o", "provider_type": "remote::openai", "metadata": {}, "model_type": "llm"}'
