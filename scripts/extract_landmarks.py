
import cv2
import mediapipe as mp
import numpy as np
import pandas as pd
from pathlib import Path

VIDEO_DIR = Path("Kirana_ISL_Synthetic_Dataset")
MODEL_PATH = Path("models/hand_landmarker.task")
OUTPUT_DIR = Path("processed")
OUTPUT_DIR.mkdir(exist_ok=True)

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode

records = []

# Keep timestamps increasing across ALL videos
timestamp_ms = 0

options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=str(MODEL_PATH)),
    running_mode=RunningMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=0.5,
    min_hand_presence_confidence=0.5,
    min_tracking_confidence=0.5
)

with HandLandmarker.create_from_options(options) as landmarker:

    for video in VIDEO_DIR.rglob("*"):

        if video.suffix.lower() not in [".mp4", ".mov", ".avi"]:
            continue

        # Grocery name is the parent folder of Member folder
        label = video.parent.parent.name.lower()

        cap = cv2.VideoCapture(str(video))
        frame_no = 0

        print(f"\nProcessing: {video}")

        try:
            while cap.isOpened():

                ret, frame = cap.read()

                if not ret:
                    break

                frame_no += 1

                # Process every third frame
                if frame_no % 3 != 0:
                    continue

                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

                mp_image = mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=rgb
                )

                # Globally increasing timestamp prevents MediaPipe errors
                timestamp_ms += 100

                result = landmarker.detect_for_video(
                    mp_image, timestamp_ms
                )

                if result.hand_landmarks:

                    for hand in result.hand_landmarks:

                        # Extract all 21 hand landmarks
                        points = np.array(
                            [[lm.x, lm.y, lm.z] for lm in hand],
                            dtype=float
                        )

                        # Normalize landmarks relative to wrist
                        points = points - points[0]

                        scale = np.max(np.abs(points))

                        if scale > 0:
                            points = points / scale

                        row = {
                            "label": label,
                            "video": video.name,
                            "frame": frame_no
                        }

                        for i, point in enumerate(points):
                            row[f"x{i}"] = point[0]
                            row[f"y{i}"] = point[1]
                            row[f"z{i}"] = point[2]

                        records.append(row)

        except Exception as e:
            print(f"Error processing {video.name}: {e}")

        finally:
            cap.release()

# Save extracted landmarks
if records:

    df = pd.DataFrame(records)

    output_file = OUTPUT_DIR / "landmarks.csv"
    df.to_csv(output_file, index=False)

    print("\n========== SUCCESS ==========")
    print("Total landmark samples:", len(df))
    print("Unique grocery labels:", df["label"].nunique())
    print("\nLabels found:")
    print(df["label"].value_counts())
    print("\nSaved:", output_file)

else:
    print("\nNo hands detected. Check videos and model file.")
