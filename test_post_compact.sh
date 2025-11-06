#!/bin/bash
# Test script dla post_compact hooka

echo "Testing post_compact hook..."

# Symuluj CLAUDE_OUTPUT z rzeczywistym tekstem z /compact
export CLAUDE_OUTPUT="Compacted. ctrl+r to see full summary"

# Wywołaj hook
/Users/aleksander/.claude/hooks/post_compact.sh