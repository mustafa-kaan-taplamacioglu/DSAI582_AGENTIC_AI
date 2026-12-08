"""The self-improvement loop of the model study (spec IM-1 to IM-9).

An Improver on the same model reads P's (or S's) scored failures on training tasks and edits one
prompt file a round; the edit is kept only if the held-out score clears the pre-registered
margin. This package may not import the ground truth, the runner, the evaluation or the study
code (amendment A8): scoring and the digest of failures are passed in as functions and text.
"""
