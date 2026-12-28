#!/bin/sh
# usage: sh models/dayone/film/export.sh check | draft <dir> [ids] | final <dir> [ids]
npx esbuild models/dayone/film/export.ts --bundle --platform=node --outfile=video_1/tmp/check/film_export.cjs --log-level=warning && node video_1/tmp/check/film_export.cjs "$@"
