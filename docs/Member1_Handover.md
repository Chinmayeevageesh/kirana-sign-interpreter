# Member 2 Handover

## Project: Kirana Sign Interpreter

### Handover From
Member 1 – Sign Vocabulary, Dataset and Landmark Processing

### Handover To
Member 2 – Model Development

### Grocery Labels
rice, milk, sugar, salt, oil, dal, wheat, tea, coffee, biscuit

### Expected Input
JSONL landmark dataset.

### Landmark Information
- 21 hand landmarks per detected hand.
- X, Y and Z coordinates.
- Participant ID.
- Grocery label.
- Sample ID.
- Frame number.
- Timestamp.

### Expected Output From Member 1
1. Extracted landmark coordinates.
2. Consistent grocery labels.
3. Participant identification.
4. Validated JSONL records.
5. Dataset documentation.

### Pending
- Actual video collection.
- Landmark extraction from collected videos.
- Final dataset validation.

### Important
Member 2 should use actual extracted landmark records for model training.
Do not treat empty landmark arrays as training samples.
