import {
    FilesetResolver,
    HandLandmarker
} from "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/+esm";
/* =========================================
   KIRANA SIGN INTERPRETER - FRONTEND
   Member 3: Frontend Development
========================================= */


/* 1. Grocery Items and Kannada Names */

const groceryItems = {
    rice: "ಅಕ್ಕಿ",
    milk: "ಹಾಲು",
    sugar: "ಸಕ್ಕರೆ",
    salt: "ಉಪ್ಪು",
    oil: "ಎಣ್ಣೆ",
    dal: "ಬೇಳೆ",
    wheat: "ಗೋಧಿ",
    tea: "ಚಹಾ",
    coffee: "ಕಾಫಿ",
    biscuit: "ಬಿಸ್ಕತ್ತು"
};


/* 2. Display Recognition Result */

function showResult(label) {
    const englishResult = document.getElementById("englishResult");
    const kannadaResult = document.getElementById("kannadaResult");
    const status = document.getElementById("recognitionStatus");

    const item = typeof label === "string"
        ? label.trim().toLowerCase()
        : "";

    if (Object.prototype.hasOwnProperty.call(groceryItems, item)) {
        englishResult.textContent =
            item.charAt(0).toUpperCase() + item.slice(1);

        kannadaResult.textContent = groceryItems[item];

        status.textContent = "Sign recognized successfully!";
        status.style.color = "green";
    } else {
        englishResult.textContent = "Sign not recognized";
        kannadaResult.textContent = "-";

        status.textContent = "Unknown sign. Please try again.";
        status.style.color = "red";
    }
}


/* 3. Simulate Backend Recognition */

function simulateBackendResponse(label) {
    const status = document.getElementById("recognitionStatus");

    status.textContent = "Recognizing sign...";
    status.style.color = "#175cd3";

    setTimeout(() => {
        const response = {
            label: label,
            recognized: label !== "unknown",
            distance: label === "unknown" ? null : 0.12,
            status: label === "unknown"
                ? "unknown"
                : "recognized"
        };

        if (response.recognized) {
            showResult(response.label);
        } else {
            showResult(null);
        }
    }, 1000);
}

window.simulateBackendResponse = simulateBackendResponse;

/* 4. Kannada Text-to-Speech */

document.getElementById("speakButton")
    .addEventListener("click", () => {

        const text = document.getElementById("kannadaResult")
            .textContent.trim();

        if (text === "-" || !text) {
            alert("Please recognize a grocery item first.");
            return;
        }

        if (!("speechSynthesis" in window)) {
            alert("Text-to-speech is not supported in this browser.");
            return;
        }

        const speech = new SpeechSynthesisUtterance(text);

        speech.lang = "kn-IN";
        speech.rate = 0.85;

        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(speech);
    });


/* =========================================
   5. MEDIAPIPE HAND RECOGNITION
========================================= */

let cameraStream = null;
let handLandmarker = null;

let recognitionRunning = false;
let animationFrameId = null;

let landmarkFrames = [];

let lastCapturedTime = 0;
let lastRecognitionTime = 0;
let requestInProgress = false;

const webcam = document.getElementById("webcam");
const startCameraButton = document.getElementById("startCamera");

const statusElement = document.getElementById("recognitionStatus");

// Adjust these after testing.
const FRAME_INTERVAL = 200;
const REQUIRED_FRAMES = 20;

// Minimum pause between recognition requests
const RECOGNITION_COOLDOWN = 2000;

const CAPTURE_DURATION = FRAME_INTERVAL * REQUIRED_FRAMES;

const API_URL = "http://localhost:8000/api/recognize";


/* 5.1 Initialize MediaPipe */

async function initializeHandLandmarker() {

    if (handLandmarker) {
        return;
    }

    statusElement.textContent = "Loading hand recognition model...";
    statusElement.style.color = "#175cd3";

    const vision = await FilesetResolver.forVisionTasks(
        "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm"
    );

    handLandmarker = await HandLandmarker.createFromOptions(
        vision,
        {
            baseOptions: {
                modelAssetPath: "./hand_landmarker.task",
                delegate: "GPU"
            },

            runningMode: "VIDEO",

            numHands: 1,

            minHandDetectionConfidence: 0.5,
            minHandPresenceConfidence: 0.5,
            minTrackingConfidence: 0.5
        }
    );

    console.log("MediaPipe Hand Landmarker initialized.");
}


/* 5.2 Normalize landmarks
   Uses Member 1's normalization approach.
*/

function normalizeLandmarks(landmarks) {

    if (!landmarks || landmarks.length !== 21) {
        throw new Error("Expected 21 hand landmarks.");
    }

    const points = landmarks.map(point => [
        Number(point.x),
        Number(point.y),
        Number(point.z)
    ]);

    // Validate coordinates.
    for (const point of points) {

        if (!point.every(Number.isFinite)) {
            throw new Error("Invalid landmark coordinates.");
        }
    }

    // Translate wrist to origin.
    const wrist = points[0];

    const translated = points.map(point => [
        point[0] - wrist[0],
        point[1] - wrist[1],
        point[2] - wrist[2]
    ]);

    // Scale using maximum XY radius.
    const scale = Math.max(
        ...translated.map(point =>
            Math.hypot(point[0], point[1])
        )
    );

    if (!Number.isFinite(scale) || scale < 1e-8) {
        throw new Error("Degenerate hand landmarks.");
    }

    return translated.map(point => [
        point[0] / scale,
        point[1] / scale,
        point[2] / scale
    ]);
}


/* 5.3 Capture video landmarks */

function processVideoFrame() {

    if (!recognitionRunning || !handLandmarker) {
        return;
    }

    if (
        webcam.readyState >= 2 &&
        webcam.videoWidth > 0 &&
        webcam.videoHeight > 0
    ) {

        const now = performance.now();

        const result = handLandmarker.detectForVideo(
            webcam,
            now
        );

        if (
            result.landmarks &&
            result.landmarks.length > 0
        ) {

            const landmarks = result.landmarks[0];

            try {

                const normalized = normalizeLandmarks(landmarks);

                if (now - lastCapturedTime >= FRAME_INTERVAL) {

                    landmarkFrames.push(normalized);

                    lastCapturedTime = now;
                }

                statusElement.textContent =
                    `Hand detected. Collecting frames: ${landmarkFrames.length}/${REQUIRED_FRAMES}`;

                statusElement.style.color = "#175cd3";

                if (
    landmarkFrames.length >= REQUIRED_FRAMES &&
    !requestInProgress &&
    now - lastRecognitionTime >= RECOGNITION_COOLDOWN
) {

    const sequence = landmarkFrames.slice(
        0,
        REQUIRED_FRAMES
    );

    // Clear collected frames for the next prediction.
    landmarkFrames = [];

    // Record when this prediction starts.
    lastRecognitionTime = now;

    sendLandmarksToBackend(sequence);
}


            } catch (error) {

                console.error("Landmark processing error:", error);
            }

        } else {

            statusElement.textContent =
                "No hand detected. Show your hand clearly.";

            statusElement.style.color = "#b45309";

            landmarkFrames = [];
        }
    }

    animationFrameId = requestAnimationFrame(processVideoFrame);
}


/* 5.4 Send landmarks to FastAPI */

async function sendLandmarksToBackend(frames) {

    if (requestInProgress) {
        return;
    }

    requestInProgress = true;

    try {

        statusElement.textContent =
            "Recognizing sign...";

        statusElement.style.color = "#175cd3";

        document.getElementById("englishResult").textContent =
    "Recognizing...";

document.getElementById("kannadaResult").textContent = "-";

        const response = await fetch(API_URL, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                landmarks: frames
            })

        });

        if (!response.ok) {

            const errorText = await response.text();

            throw new Error(
                `Backend error ${response.status}: ${errorText}`
            );
        }

        const data = await response.json();

        console.log("Backend recognition:", data);

        if (
            data.recognized === true &&
            typeof data.label === "string"
        ) {

            showResult(data.label);

        } else {

            showResult(null);
        }

    } catch (error) {

        console.error("Recognition request failed:", error);

        statusElement.textContent =
            "Recognition failed. Check the backend connection.";

        statusElement.style.color = "red";

    } finally {

        requestInProgress = false;
    }
}


/* 5.5 Start Camera */

startCameraButton.addEventListener("click", async () => {

    try {

        startCameraButton.disabled = true;

        statusElement.textContent =
            "Starting camera...";

        statusElement.style.color = "#175cd3";

        await initializeHandLandmarker();

        if (!navigator.mediaDevices?.getUserMedia) {

            throw new Error(
                "Camera API is unavailable. Use localhost or HTTPS."
            );
        }

        cameraStream = await navigator.mediaDevices.getUserMedia({

            video: {
                facingMode: "user"
            },

            audio: false

        });

        webcam.srcObject = cameraStream;

        await webcam.play();

        landmarkFrames = [];

        lastCapturedTime = 0;
        lastRecognitionTime = 0;

        recognitionRunning = true;

        statusElement.textContent =
            "Camera ready. Show a grocery sign.";

        statusElement.style.color = "#175cd3";

        processVideoFrame();

    } catch (error) {

        console.error("Camera initialization failed:", error);

        statusElement.textContent =
            "Unable to start recognition.";

        statusElement.style.color = "red";

        if (cameraStream) {

            cameraStream.getTracks().forEach(track => track.stop());

            cameraStream = null;
        }

        recognitionRunning = false;

    } finally {

        startCameraButton.disabled = false;
    }

});

/* 6. Kannada-to-English Translation Dictionary */

const replyTranslations = {

    // Grocery items
    "ಅಕ್ಕಿ": "Rice",
    "ಹಾಲು": "Milk",
    "ಸಕ್ಕರೆ": "Sugar",
    "ಉಪ್ಪು": "Salt",
    "ಎಣ್ಣೆ": "Oil",
    "ಬೇಳೆ": "Dal",
    "ಗೋಧಿ": "Wheat",
    "ಚಹಾ": "Tea",
    "ಕಾಫಿ": "Coffee",

    // Biscuit spelling variations
    "ಬಿಸ್ಕತ್ತು": "Biscuit",
    "ಬಿಸ್ಕಟ್ಟು": "Biscuit",
    "ಬಿಸ್ಕೆಟ್": "Biscuit",

    // Other useful words
    "ನೀರು": "Water",
    "ಅಂಗಡಿ": "Shop",
    "ತರಕಾರಿ": "Vegetables",

    // Greetings
    "ಹಲೋ": "Hello",
    "ನಮಸ್ಕಾರ": "Hello",
    "ಹೇಗಿದ್ದೀರಾ": "How are you?",
    "ಚೆನ್ನಾಗಿದ್ದೇನೆ": "I am fine",
    "ಸ್ವಾಗತ": "Welcome",
    "ಧನ್ಯವಾದ": "Thank you",
    "ದಯವಿಟ್ಟು": "Please",
    "ಕ್ಷಮಿಸಿ": "Sorry",
    "ಸರಿ": "Okay",

    // Shopkeeper conversations
    "ಎಷ್ಟು": "How much?",
    "ಎಷ್ಟು ಬೇಕು": "How much do you need?",
    "ಏನು ಬೇಕು": "What do you need?",
    "ಅಕ್ಕಿ ಬೇಕಾ": "Do you want rice?",
    "ಹಾಲು ಬೇಕಾ": "Do you want milk?",
    "ಸಕ್ಕರೆ ಬೇಕಾ": "Do you want sugar?",

    // Prices
    "ಹತ್ತು ರೂಪಾಯಿ": "Ten rupees",
    "ಇಪ್ಪತ್ತು ರೂಪಾಯಿ": "Twenty rupees",
    "ಐವತ್ತು ರೂಪಾಯಿ": "Fifty rupees",
    "ನೂರು ರೂಪಾಯಿ": "One hundred rupees",

    // Other responses
    "ಇಲ್ಲ": "No",
    "ಹೌದು": "Yes",
    "ನಾಳೆ ಬನ್ನಿ": "Come tomorrow",
    "ಸ್ಟಾಕ್ ಇಲ್ಲ": "Out of stock"
};


/* 7. Translate Kannada Text into English */

function translateKannada(text) {

    const cleaned = text
        .trim()
        .replace(/[.,!?।,，!?]/g, "")
        .replace(/\s+/g, " ");

    const spokenKannada = document.getElementById("spokenKannada");
    const translatedEnglish = document.getElementById("translatedEnglish");

    spokenKannada.textContent = text;

    const translation = replyTranslations[cleaned];

    if (translation) {
        translatedEnglish.textContent = translation;
        translatedEnglish.style.color = "#167a52";
    } else {
        translatedEnglish.textContent =
            "Translation not available for this phrase.";

        translatedEnglish.style.color = "#b45309";
    }
}


/* 8. Translate Manually Typed Kannada */

document.getElementById("translateButton")
    .addEventListener("click", () => {

        const text = document.getElementById("kannadaInput").value;

        if (!text.trim()) {
            alert("Please enter Kannada text.");
            return;
        }

        translateKannada(text);
    });


/* 9. Kannada Speech Recognition */

const SpeechRecognition =
    window.SpeechRecognition ||
    window.webkitSpeechRecognition;

const listenButton = document.getElementById("listenButton");
const listeningStatus = document.getElementById("listeningStatus");

if (SpeechRecognition) {

    const recognition = new SpeechRecognition();

    recognition.lang = "kn-IN";
    recognition.continuous = false;
    recognition.interimResults = false;

    let isListening = false;

    listenButton.addEventListener("click", () => {

        if (isListening) {
            return;
        }

        try {
            recognition.start();
        } catch (error) {
            listeningStatus.textContent =
                "Unable to start listening. Please try again.";

            console.error("Speech recognition error:", error);
        }
    });

    recognition.onstart = () => {
        isListening = true;
        listenButton.disabled = true;
        listeningStatus.textContent = "Listening to Kannada...";
    };

    recognition.onresult = (event) => {

        const spokenText = event.results[0][0].transcript;

        listeningStatus.textContent = "Speech captured!";

        document.getElementById("kannadaInput").value = spokenText;

        translateKannada(spokenText);
    };

    recognition.onerror = (event) => {

        listeningStatus.textContent =
            "Speech recognition error: " + event.error;
    };

    recognition.onend = () => {

        isListening = false;
        listenButton.disabled = false;

        if (listeningStatus.textContent === "Listening to Kannada...") {
            listeningStatus.textContent = "Listening stopped.";
        }
    };

} else {

    listenButton.disabled = true;

    listeningStatus.textContent =
        "Speech recognition is not supported in this browser.";
}
