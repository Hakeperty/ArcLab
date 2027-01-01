#!/bin/sh
# Proves the checker and builds it as build/arclab-check. ARCPROOF is the compiler; without it the one in ../arcproof is taken.
set -e
cd "$(dirname "$0")"
mkdir -p build
rm -f build/arclab-check
"${ARCPROOF:-../arcproof/bootstrap/arcproof}" build src/check.arcp -o build/arclab-check
