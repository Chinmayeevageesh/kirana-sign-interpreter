"""Extract normalized 21-point hand-landmark sequences from Member 1's videos.

Expected input:
Kirana_ISL_Synthetic_Dataset/raw/<label>/<video>.mp4
Filename examples:
P01_rice_front_sitting_light.mp4
P02_rice_back_standing_dim.mp4
P03_rice_front_standing_light.mp4
YT_rice_reference.mp4

The parent folder supplies the grocery label. Participant files must start P01/P02/P03;
YouTube reference files must start YT or YOUTUBE.
"""
from __future__ import annotations
import csv, json, re
from pathlib import Path
import cv2

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "Kirana_ISL_Synthetic_Dataset" / "raw"
OUT = ROOT / "Kirana_ISL_Synthetic_Dataset" / "processed" / "landmarks.jsonl"
META = ROOT / "Kirana_ISL_Synthetic_Dataset" / "metadata" / "samples.csv"
REPORT = ROOT / "Kirana_ISL_Synthetic_Dataset" / "reports" / "landmark_extraction_report.csv"
MODEL = ROOT / "models" / "hand_landmarker.task"
LABELS = {"rice", "milk", "sugar", "salt", "oil", "dal", "wheat", "tea", "coffee", "biscuit"}

import sys
sys.path.insert(0, str(ROOT))
from src.landmark_processing.extractor import HandLandmarkDetector
from src.landmark_processing.preprocessing import normalize_landmarks


def identify_source(path: Path):
    stem = path.stem
    upper = stem.upper()
    if upper.startswith(("YOUTUBE_", "YT_", "YOUTUBE-", "YT-")):
        return "youtube", "external_youtube", "youtube_reference"
    match = re.match(r"^(P0[1-3])(?:[_-]|$)", upper)
    if match:
        pid = match.group(1)
        return "participant_video", pid, "S01"
    raise ValueError(
        f"Filename must start P01_, P02_, P03_, YT_ or YOUTUBE_: {path.name}"
    )


def main():
    if not MODEL.exists():
        raise SystemExit(f"MediaPipe model missing: {MODEL}")
    if not RAW.exists():
        raise SystemExit(f"Create video folders first: {RAW}")

    videos = []
    for folder in RAW.iterdir():
        if folder.is_dir() and folder.name.lower() in LABELS:
            videos.extend((folder, p) for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in {".mp4", ".mov", ".avi", ".mkv"})
    if not videos:
        raise SystemExit(f"No videos found. Put videos under {RAW}/<grocery-item>/")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    META.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    metadata, report = [], []
    successful, failed = 0, 0

    # Overwrite outputs each run to prevent duplicate records on reruns.
    with OUT.open("w", encoding="utf-8") as out:
        for folder, video in sorted(videos, key=lambda x: str(x[1]).lower()):
            label = folder.name.lower()
            try:
                source_type, participant_id, session_id = identify_source(video)
            except ValueError as exc:
                print("SKIPPED:", exc)
                failed += 1
                continue

            cap = cv2.VideoCapture(str(video))
            if not cap.isOpened():
                print("FAILED TO OPEN:", video)
                failed += 1
                continue
            fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
            if fps <= 0: fps = 25.0
            frames, frame_index, last_ts = [], 0, -1
            try:
                with HandLandmarkDetector(str(MODEL), video_mode=True) as detector:
                    while True:
                        ok, frame = cap.read()
                        if not ok: break
                        # Sample roughly 5 frames per second; adjust if desired.
                        interval = max(1, round(fps / 5))
                        if frame_index % interval == 0:
                            ts = max(int(frame_index * 1000 / fps), last_ts + 1)
                            last_ts = ts
                            hands = detector.detect(frame, timestamp_ms=ts)
                            if hands:
                                points = normalize_landmarks(hands[0]).tolist()
                                frames.append({"timestamp_ms": ts, "landmarks": points})
                        frame_index += 1
            except Exception as exc:
                print(f"EXTRACTION ERROR {video.name}: {exc}")
                failed += 1
                cap.release()
                continue
            cap.release()
            if len(frames) < 2:
                print(f"NO/INSUFFICIENT HAND LANDMARKS: {video.name}")
                failed += 1
                continue

            sample_id = re.sub(r"[^A-Za-z0-9_-]", "_", f"{label}_{video.stem}")
            # Capture variation keywords from the filename for the metadata sheet.
            low = video.stem.lower()
            position = next((x for x in ("front", "back") if x in low), "not_specified")
            posture = next((x for x in ("sitting", "standing") if x in low), "not_specified")
            lighting = next((x for x in ("light", "dim", "lowlight", "dark") if x in low), "not_specified")
            record = {
                "schema_version": "1.1", "sample_id": sample_id, "label": label,
                "participant_id": participant_id, "session_id": session_id,
                "sign_type": "dynamic", "source_type": source_type,
                "quality": "needs_review", "frames": frames
            }
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            metadata.append({
                "sample_id": sample_id, "label": label, "participant_id": participant_id,
                "session_id": session_id, "source_type": source_type,
                "video_filename": video.name, "position": position,
                "posture": posture, "lighting": lighting,
                "frame_count": len(frames), "landmark_extraction_status": "success",
                "vocabulary_verification_status": "pending", "review_status": "needs_review"
            })
            successful += 1
            print(f"OK {label}/{video.name}: {len(frames)} frames ({participant_id})")

    fields = ["sample_id", "label", "participant_id", "session_id", "source_type", "video_filename", "position", "posture", "lighting", "frame_count", "landmark_extraction_status", "vocabulary_verification_status", "review_status"]
    with META.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields); writer.writeheader(); writer.writerows(metadata)
    with REPORT.open("w", newline="", encoding="utf-8-sig") as f:
        fields2 = ["label", "videos_found", "samples_extracted", "failed"]
        writer = csv.DictWriter(f, fieldnames=fields2); writer.writeheader()
        for label in sorted(LABELS):
            found = sum(1 for folder, _ in videos if folder.name.lower() == label)
            done = sum(1 for row in metadata if row["label"] == label)
            writer.writerow({"label": label, "videos_found": found, "samples_extracted": done, "failed": found-done})
    print(f"\nFINISHED: {successful} extracted, {failed} skipped/failed")
    print("Landmarks:", OUT)
    print("Metadata:", META)
    print("Report:", REPORT)
    print("Expected target: 190 videos total (19 per grocery item).")

if __name__ == "__main__": main()
