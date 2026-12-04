#!/bin/bash
set -eu
exec python /tests/grade.py --repo /app --tests /tests --log-dir /logs/verifier
