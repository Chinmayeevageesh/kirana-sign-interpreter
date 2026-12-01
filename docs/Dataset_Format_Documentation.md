# Dataset Format Documentation

## Project: Kirana Sign Interpreter

### Storage Format
JSONL (JSON Lines)

### Each Record Contains
- sample_id
- participant_id
- grocery_label
- video_id
- frame_number
- landmarks
- timestamp

### Landmark Structure
Each detected hand contains 21 landmarks.

Each landmark stores:
- X coordinate
- Y coordinate
- Z coordinate

### Example Record

{
  "sample_id": "P01_RICE_001",
  "participant_id": "P01",
  "grocery_label": "rice",
  "frame_number": 1,
  "landmarks": []
}

### Important
- One JSON object per line.
- Do not add records without actual extracted data.
- Maintain consistent labels.
- Keep participant IDs unchanged.

### Status
Format documentation completed.
Actual dataset population pending videos.
