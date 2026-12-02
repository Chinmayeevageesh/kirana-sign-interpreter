import csv
import json
from pathlib import Path
from collections import defaultdict

import numpy as np

BASE_DIR = Path(__file__).resolve().parent

CSV_DATASET_PATH = BASE_DIR / "processed" / "landmarks.csv"

JSONL_DATASET_PATH = (
    BASE_DIR
    / "Kirana_ISL_Synthetic_Dataset"
    / "processed"
    / "landmarks.jsonl"
)


def load_csv_dataset():
    groups = defaultdict(list)

    with CSV_DATASET_PATH.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        reader = csv.DictReader(file)

        for row in reader:
            label = row["label"].strip().lower()
            video = row["video"].strip()
            frame_number = int(row["frame"])

            landmarks = []

            for i in range(21):
                point = [
                    float(row[f"x{i}"]),
                    float(row[f"y{i}"]),
                    float(row[f"z{i}"]),
                ]
                landmarks.append(point)

            landmarks = np.asarray(landmarks, dtype=float)

            if landmarks.shape != (21, 3):
                raise ValueError("Invalid landmark shape")

            if not np.all(np.isfinite(landmarks)):
                raise ValueError("Invalid landmark values")

            groups[(label, video)].append(
                (frame_number, landmarks)
            )

    samples = []

    for (label, video), frames in groups.items():
        frames.sort(key=lambda item: item[0])

        samples.append({
            "label": label,
            "sample_id": f"{label}:{video}",
            "frames": np.asarray(
                [landmarks for _, landmarks in frames]
            ),
        })

    if not samples:
        raise ValueError("No valid CSV samples found")

    return samples


def load_jsonl_dataset():
    samples = []

    with JSONL_DATASET_PATH.open(
        "r", encoding="utf-8-sig"
    ) as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue

            record = json.loads(line)

            if record.get("source_type") != "youtube":
                continue

            frames = []

            for frame in record.get("frames", []):
                landmarks = np.asarray(
                    frame["landmarks"], dtype=float
                )

                if landmarks.shape != (21, 3):
                    raise ValueError(
                        f"Invalid landmarks on line {line_number}"
                    )

                frames.append(landmarks)

            if frames:
                samples.append({
                    "label": record["label"],
                    "sample_id": record["sample_id"],
                    "frames": np.asarray(frames),
                })

    if not samples:
        raise ValueError("No valid YouTube samples found")

    return samples


def load_dataset():
    if CSV_DATASET_PATH.exists():
        return load_csv_dataset()

    if JSONL_DATASET_PATH.exists():
        return load_jsonl_dataset()

    raise FileNotFoundError("No dataset file found")