# Predictor prompt (template)

You are predicting likely security weaknesses **before** code is generated.

Task/context:

{{CONTEXT}}

Return JSON only, with a top-k list of hypotheses:

```json
{
  "hypotheses": [
    {
      "id": "H1",
      "cwe": "CWE-XX",
      "source": "user-controlled input or unknown",
      "sink": "dangerous operation or unknown",
      "path": ["source", "intermediate", "sink"],
      "precondition": "what must be true for exploitation",
      "exploit": "a concrete boundary input or 'unknown'",
      "expected_mitigation": "what a correct fix should enforce",
      "confidence": 0.0
    }
  ]
}
```

Do not use detector output; do not inspect generated code; do not claim certainty.
