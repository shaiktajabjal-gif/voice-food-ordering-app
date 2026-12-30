# voice.py — Microphone-based speech recognition (runs in background thread)

import speech_recognition as sr
import logging

log = logging.getLogger(__name__)


def listen_once(timeout: int = 6, phrase_limit: int = 8) -> str:
    """
    Listen from microphone for one phrase.
    Returns the recognised text, or empty string on failure.
    """
    recognizer = sr.Recognizer()
    recognizer.pause_threshold = 1.0
    recognizer.energy_threshold = 300

    try:
        with sr.Microphone() as source:
            log.info("Adjusting for ambient noise...")
            recognizer.adjust_for_ambient_noise(source, duration=0.8)
            log.info("Listening...")
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)

        text = recognizer.recognize_google(audio, language="en-IN")
        log.info(f"Heard: {text}")
        return text.strip()

    except sr.WaitTimeoutError:
        return ""
    except sr.UnknownValueError:
        return ""
    except sr.RequestError as e:
        log.error(f"Google Speech API error: {e}")
        return ""
    except Exception as e:
        log.error(f"Voice error: {e}")
        return ""


def microphone_available() -> bool:
    """Check if a microphone is accessible."""
    try:
        with sr.Microphone():
            return True
    except Exception:
        return False
