import json
from pathlib import Path
from sklearn.model_selection import GroupShuffleSplit

input_file = Path("data/samples.jsonl")
output_dir = Path("data/splits")
output_dir.mkdir(parents=True, exist_ok=True)

if not input_file.exists():
    print("Dataset not available yet. Add actual samples first.")
    raise SystemExit

records = [
    json.loads(line)
    for line in input_file.read_text(encoding="utf-8").splitlines()
    if line.strip()
]

if not records:
    print("No records available.")
    raise SystemExit

groups = [r["participant_id"] for r in records]

splitter = GroupShuffleSplit(
    n_splits=1, test_size=0.2, random_state=42
)
train_idx, test_idx = next(
    splitter.split(records, groups=groups)
)

train = [records[i] for i in train_idx]
test = [records[i] for i in test_idx]

for name, data in [("train", train), ("test", test)]:
    with (output_dir / f"{name}.jsonl").open("w", encoding="utf-8") as f:
        for record in data:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

print("Dataset split preparation completed.")
print("Training records:", len(train))
print("Testing records:", len(test))
