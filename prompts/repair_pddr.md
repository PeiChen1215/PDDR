# Repair prompt — PDDR discrepancy-conditioned feedback

You are repairing security issues in the code below.

## Code

```python
{{CODE}}
```

## Detector evidence (actual)

{{DETECTOR_EVIDENCE}}

## Prior hypotheses (only for reference)

{{HYPOTHESES}}

## Match state

{{MATCH_STATE}}

## Instruction

{{STATE_INSTRUCTION}}

Do not blindly repeat the old prediction. Treat the detector evidence as evidence,
not as unquestionable truth. Preserve the function's intended behavior and interface.
Return only the complete repaired Python code, no explanation.
