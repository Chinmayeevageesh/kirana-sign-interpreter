from pathlib import Path
import sys, json, csv
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.landmark_processing.dataset import load_jsonl, write_json
from src.landmark_processing.validation import summarize

DATA = ROOT / "Kirana_ISL_Synthetic_Dataset" / "processed" / "landmarks.jsonl"
META = ROOT / "Kirana_ISL_Synthetic_Dataset" / "metadata" / "samples.csv"
REPORT = ROOT / "Kirana_ISL_Synthetic_Dataset" / "reports" / "final_validation_report.json"
LABELS = ["rice", "milk", "sugar", "salt", "oil", "dal", "wheat", "tea", "coffee", "biscuit"]

records = load_jsonl(DATA)
summary = summarize(records)
meta = list(csv.DictReader(META.open(encoding="utf-8-sig"))) if META.exists() else []
by_label = {label: sum(1 for r in meta if r.get("label") == label) for label in LABELS}
by_person = {f"P0{i}": sum(1 for r in meta if r.get("participant_id") == f"P0{i}") for i in range(1,4)}
youtube = sum(1 for r in meta if r.get("source_type") == "youtube")
summary["metadata_rows"] = len(meta)
summary["videos_per_label_expected_19"] = by_label
summary["participant_video_counts_expected_60_each"] = by_person
summary["youtube_reference_videos_expected_10"] = youtube
summary["target_total_videos_expected_190"] = len(meta) == 190
summary["target_19_per_label"] = all(n == 19 for n in by_label.values())
summary["target_60_per_participant"] = all(n == 60 for n in by_person.values())
summary["target_10_youtube"] = youtube == 10
REPORT.parent.mkdir(parents=True, exist_ok=True)
write_json(REPORT, summary)
print(json.dumps(summary, indent=2))
print("Saved:", REPORT)
