#!/bin/bash
set -eu
cd /app
git apply --whitespace=nowarn /solution/reference.patch
