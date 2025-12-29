#!/bin/bash

# Generate Protocol Buffer code for Python and TypeScript

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
PROTO_DIR="$PROJECT_ROOT/protos"
BACKEND_OUT="$PROJECT_ROOT/backend/src/test_automation_agent/proto"

echo "Generating Python protobuf files..."

# Ensure output directory exists
mkdir -p "$BACKEND_OUT"

# Generate Python files
python -m grpc_tools.protoc \
    -I"$PROTO_DIR" \
    --python_out="$BACKEND_OUT" \
    --grpc_python_out="$BACKEND_OUT" \
    --pyi_out="$BACKEND_OUT" \
    "$PROTO_DIR/test_automation.proto"

# Fix imports in generated files
cd "$BACKEND_OUT"
for file in *_pb2_grpc.py; do
    if [[ -f "$file" ]]; then
        sed -i '' 's/import test_automation_pb2/from . import test_automation_pb2/' "$file" 2>/dev/null || \
        sed -i 's/import test_automation_pb2/from . import test_automation_pb2/' "$file"
    fi
done

echo "Proto generation complete!"
echo "Generated files in: $BACKEND_OUT"
