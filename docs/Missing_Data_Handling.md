# Missing Data Handling

## Project: Kirana Sign Interpreter

### Purpose
Handle frames where MediaPipe cannot detect a hand.

### Rules
1. Check whether hand landmarks are detected.
2. If detected, store all 21 landmarks.
3. If not detected, mark the frame as missing.
4. Never generate artificial coordinates.
5. Record extraction errors for review.
6. Exclude invalid samples from model training.
7. Maintain the original sample and participant IDs.

### Validation
- Check for missing coordinates.
- Check for incomplete landmark records.
- Check for invalid labels.
- Check for duplicate sample IDs.

### Status
Documentation prepared.
Actual dataset testing pending video collection.
