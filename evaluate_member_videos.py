import json
import numpy as np
from collections import defaultdict
from recognition.recognizer import SignRecognizer

DATA_PATH = "data/processed/member_landmarks.jsonl"
MAX_FRAMES = 25
THRESHOLD = 0.40

MEMBERS = ["Member_2", "Member_3", "Member_4"]


def load_dataset():
    records = []

    with open(DATA_PATH, "r") as file:
        for line in file:
            record = json.loads(line)

            frames = np.asarray(
                [frame["landmarks"] for frame in record["frames"]],
                dtype=float
            )

            if len(frames) == 0:
                continue

            # Uniformly sample at most 25 frames per video.
            indices = np.linspace(
                0, len(frames) - 1,
                num=min(MAX_FRAMES, len(frames)),
                dtype=int
            )

            records.append({
                "label": record["label"],
                "member": record["member"],
                "sample_id": record["sample_id"],
                "sequence": frames[indices]
            })

    return records


def evaluate_member(records, test_member):
    train = [r for r in records if r["member"] != test_member]
    test = [r for r in records if r["member"] == test_member]

    X_train = [r["sequence"] for r in train]
    y_train = [r["label"] for r in train]

    model = SignRecognizer(distance_threshold=THRESHOLD)
    model.fit(X_train, y_train)

    correct = 0
    recognized = 0
    category_results = defaultdict(lambda: [0, 0, 0])

    print("\n" + "=" * 55)
    print("TESTING MEMBER:", test_member)
    print("Training videos:", len(train))
    print("Testing videos:", len(test))
    print("=" * 55)

    for sample in test:
        result = model.predict(sample["sequence"])
        label = sample["label"]

        category_results[label][1] += 1

        if result["recognized"]:
            recognized += 1
            category_results[label][2] += 1

        if result["label"] == label:
            correct += 1
            category_results[label][0] += 1

    total = len(test)

    accuracy = (correct / total * 100) if total else 0
    coverage = (recognized / total * 100) if total else 0

    print(f"\nCorrect predictions: {correct}/{total}")
    print(f"Overall accuracy: {accuracy:.2f}%")
    print(f"Recognition coverage: {coverage:.2f}%")

    print("\nCATEGORY-WISE RESULTS")
    print("-" * 55)

    for label in sorted(category_results):
        right, count, accepted = category_results[label]
        score = right / count * 100
        print(
            f"{label:10s} | Correct: {right}/{count} "
            f"| Accuracy: {score:.2f}% "
            f"| Recognized: {accepted}/{count}"
        )

    return correct, total, recognized


def main():
    records = load_dataset()

    print("Loaded videos:", len(records))
    print("Frame sampling limit:", MAX_FRAMES)
    print("Unknown rejection threshold:", THRESHOLD)

    total_correct = 0
    total_tested = 0
    total_recognized = 0

    for member in MEMBERS:
        correct, tested, recognized = evaluate_member(records, member)

        total_correct += correct
        total_tested += tested
        total_recognized += recognized

    print("\n" + "=" * 55)
    print("FINAL COMBINED RESULTS")
    print("=" * 55)
    print(f"Total correct: {total_correct}/{total_tested}")
    print(
        "Overall accuracy:",
        f"{total_correct / total_tested * 100:.2f}%"
        if total_tested else "N/A"
    )
    print(
        "Recognition coverage:",
        f"{total_recognized / total_tested * 100:.2f}%"
        if total_tested else "N/A"
    )


if __name__ == "__main__":
    main()
