#!/bin/sh
# Type-check and bundle the Remotion project
npx tsc -p . && npx remotion bundle src/index.ts --out-dir=output/bundle > output/bundle.log 2>&1 || { tail -20 output/bundle.log; exit 1; }
