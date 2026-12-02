import cv2
import time
import numpy as np
import mediapipe as mp

import json
from pathlib import Path
from collections import Counter
from recognition.recognizer import SignRecognizer


# ---------------- CONFIGURATION ----------------

CAMERA_INDEX = 0
CAPTURE_SECONDS = 2.5
MAX_SEQUENCE_FRAMES = 30

MODEL_PATH = "models/hand_landmarker.task"


# ---------------- LOAD TRAINING DATA ----------------

print("\nLoading clean multi-video training dataset...")

DATASET_PATH = Path("data/processed/member_landmarks.jsonl")
MAX_TRAIN_FRAMES = 25

X_train = []
y_train = []

with open(DATASET_PATH, "r", encoding="utf-8") as file:
    for line in file:
        record = json.loads(line)

        # Exclude conflicting duplicate Milk/Rice recordings.
        if (
            record.get("member") == "Member_2"
            and record.get("label") in {"milk", "rice"}
        ):
            continue

        if not record.get("frames"):
            continue

        frames = np.asarray(
            [f["landmarks"] for f in record["frames"]],
            dtype=np.float32
        )

        if frames.ndim != 3 or frames.shape[1:] != (21, 3):
            continue

        # Match the 25-frame limit used during evaluation.
        if len(frames) > MAX_TRAIN_FRAMES:
            indices = np.linspace(
                0, len(frames) - 1,
                MAX_TRAIN_FRAMES,
                dtype=int
            )
            frames = frames[indices]

        X_train.append(frames)
        y_train.append(record["label"])

recognizer = SignRecognizer(distance_threshold=0.40)
recognizer.fit(X_train, y_train)

print("Training completed!")
print("Training videos:", len(X_train))
print("Training samples by label:")

for label, count in sorted(Counter(y_train).items()):
    print(f"  {label}: {count}")


# ---------------- INITIALIZE MEDIAPIPE ----------------

options = mp.tasks.vision.HandLandmarkerOptions(
    base_options=mp.tasks.BaseOptions(
        model_asset_path=MODEL_PATH
    ),
    running_mode=mp.tasks.vision.RunningMode.VIDEO,
    num_hands=1
)

detector = mp.tasks.vision.HandLandmarker.create_from_options(
    options
)


# ---------------- OPEN WEBCAM ----------------

camera = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_AVFOUNDATION)

if not camera.isOpened():
    print("ERROR: Could not open webcam.")
    detector.close()
    raise SystemExit

print("\nWebcam started!")
print("Press SPACE to capture a sign.")
print("Press Q to quit.")


recording = False
recording_start = 0
captured_frames = []

last_result = "Waiting for sign..."
last_distance = None
last_result_time = 0

last_timestamp = 0


# ---------------- MAIN CAMERA LOOP ----------------

try:
    while True:

        success, frame = camera.read()

        if not success:
            print("Could not read webcam frame.")
            break

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        timestamp = max(
            int(time.monotonic() * 1000),
            last_timestamp + 1
        )
        last_timestamp = timestamp

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb
        )

        detection = detector.detect_for_video(
            mp_image,
            timestamp
        )

        hand_found = bool(detection.hand_landmarks)

        # Collect hand landmarks during SPACE capture.
        if recording and hand_found:

            hand = detection.hand_landmarks[0]

            points = np.array(
                [[p.x, p.y, p.z] for p in hand],
                dtype=np.float32
            )

            if points.shape == (21, 3):
                captured_frames.append(points)

        # Finish the capture after the selected duration.
        if recording and time.monotonic() - recording_start >= CAPTURE_SECONDS:

            recording = False

            if len(captured_frames) < 5:

                last_result = "Not enough hand frames. Try again."
                last_distance = None

            else:

                sequence = np.asarray(captured_frames)

                # Keep at most MAX_SEQUENCE_FRAMES evenly spaced frames.
                if len(sequence) > MAX_SEQUENCE_FRAMES:
                    indices = np.linspace(
                        0,
                        len(sequence) - 1,
                        MAX_SEQUENCE_FRAMES,
                        dtype=int
                    )
                    sequence = sequence[indices]

                try:
                    prediction = recognizer.predict(sequence)

                    if prediction["recognized"]:
                        last_result = prediction["label"].upper()
                    else:
                        last_result = "UNKNOWN SIGN"

                    last_distance = prediction["distance"]

                except ValueError as error:
                    last_result = f"Invalid hand data: {error}"
                    last_distance = None

            print("\nPrediction:", last_result)
            print("Captured hand frames:", len(captured_frames))

            if last_distance is not None:
                print("Distance:", round(last_distance, 4))

            last_result_time = time.monotonic()

        # ---------------- DISPLAY ----------------

        display = cv2.flip(frame, 1)

        if recording:
            remaining = max(
                0,
                CAPTURE_SECONDS - (time.monotonic() - recording_start)
            )

            message = f"CAPTURING SIGN... {remaining:.1f}s"
            color = (0, 165, 255)

        else:
            message = "SPACE: Capture Sign | Q: Quit"
            color = (0, 255, 0)

        cv2.putText(
            display,
            message,
            (20, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            color,
            2
        )

        hand_status = "Hand detected" if hand_found else "No hand detected"

        cv2.putText(
            display,
            hand_status,
            (20, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 0),
            2
        )

        if not recording:

            cv2.putText(
                display,
                f"Result: {last_result}",
                (20, 115),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 0),
                2
            )

            if last_distance is not None:
                cv2.putText(
                    display,
                    f"Distance: {last_distance:.3f}",
                    (20, 150),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 255, 255),
                    2
                )

        cv2.imshow("Kirana Sign Interpreter - Member 2", display)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            break

        elif key == 32 and not recording:

            recording = True
            recording_start = time.monotonic()
            captured_frames = []

            last_result = "Capturing..."
            last_distance = None

            print("\nCapturing sign... Show your hand clearly.")

finally:
    camera.release()
    detector.close()
    cv2.destroyAllWindows()

    print("\nWebcam recognition stopped.")
