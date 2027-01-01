#!/bin/sh
# Runs every test, several at once. Usage: sh run_tests.sh [person]
cd "$(dirname "$0")" || exit 1
export PERSON="${1:-alice}"
export PYTHON="$(command -v python3 || command -v python)"
out=$(mktemp -d)
for file in life:LifeTest person:PersonTest nature:NatureTest heart:HeartTest sides:SidesTest face:FaceTest looks:LooksTest maker:MakerTest; do
    grep -o 'def test_[a-z_]*' "tests/test_${file%%:*}.py" | sed "s/def /tests.test_${file%%:*}.${file##*:}./"
done | xargs -P 6 -I{} sh -c "\"\$PYTHON\" -m unittest {} > $out/{} 2>&1; echo \"\$(tail -1 $out/{})  {}\""
failed=$(grep -L '^OK' "$out"/*)
[ -z "$failed" ] && echo "All tests passed." || { echo; cat $failed; exit 1; }
