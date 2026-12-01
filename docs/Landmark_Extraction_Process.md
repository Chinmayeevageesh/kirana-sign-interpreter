# Landmark Extraction Process

## Project: Kirana Sign Interpreter

### Technology
- Python
- OpenCV
- MediaPipe Hand Landmarker

### Landmark Details
- Each hand contains 21 landmarks.
- Every landmark contains X, Y and Z coordinates.
- X represents horizontal position.
- Y represents vertical position.
- Z represents depth.

### Extraction Steps
1. Load the input video.
2. Read video frames using OpenCV.
3. Detect hands using MediaPipe.
4. Extract 21 hand landmarks.
5. Store landmark coordinates.
6. Save extracted data in JSONL format.

### Missing Data Handling
- If no hand is detected, mark the frame as missing.
- Do not generate artificial landmark coordinates.
- Record extraction errors for review.

### Output
Landmark data will be provided to Member 2 for model training and recognition.

### Status
Implementation and documentation preparation.
Actual video processing is pending video collection.
