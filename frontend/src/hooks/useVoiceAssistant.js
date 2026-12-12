import { useCallback, useEffect, useRef, useState } from "react";

const SPEECH_LANG = { en: "en-IN", ta: "ta-IN" };

const RECOGNITION_ERRORS = {
  "not-allowed": "Microphone permission was denied. Allow mic access in your browser settings.",
  "service-not-allowed": "Speech recognition is blocked by browser permissions.",
  "no-speech": "No speech was detected. Try speaking closer to your microphone.",
  "audio-capture": "No microphone was found on this device.",
  network: "Speech recognition requires an active internet connection in this browser.",
};

/**
 * Browser-based SpeechRecognition hook for English & Tamil voice input.
 */
export function useVoiceInput(language = "en") {
  const SpeechRec = typeof window !== "undefined" ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null;
  const supported = Boolean(SpeechRec);

  const recRef = useRef(null);
  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [interim, setInterim] = useState("");
  const [error, setError] = useState("");

  useEffect(() => () => { recRef.current?.abort?.(); }, []);

  const start = useCallback(() => {
    if (!SpeechRec) {
      setError("Voice input is not supported in this browser.");
      return;
    }
    setError("");
    const rec = new SpeechRec();
    rec.lang = SPEECH_LANG[language] ?? "en-IN";
    rec.continuous = true;
    rec.interimResults = true;

    rec.onstart = () => setListening(true);
    rec.onresult = (event) => {
      let finalChunk = "";
      let interimChunk = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const res = event.results[i];
        if (res.isFinal) finalChunk += `${res[0].transcript} `;
        else interimChunk += res[0].transcript;
      }
      if (finalChunk) setTranscript((prev) => `${prev}${finalChunk}`.replace(/\s+/g, " ").trimStart());
      setInterim(interimChunk);
    };
    rec.onerror = (event) => {
      setError(RECOGNITION_ERRORS[event.error] ?? "Could not capture voice input. Please try again.");
      setListening(false);
    };
    rec.onend = () => {
      setListening(false);
      setInterim("");
    };

    recRef.current = rec;
    try {
      rec.start();
    } catch {
      setError("Could not start microphone listening.");
      setListening(false);
    }
  }, [SpeechRec, language]);

  const stop = useCallback(() => {
    recRef.current?.stop?.();
    setListening(false);
    setInterim("");
  }, []);

  const clear = useCallback(() => {
    setTranscript("");
    setInterim("");
    setError("");
  }, []);

  return { supported, listening, transcript, interim, error, start, stop, clear };
}

/**
 * Browser-based SpeechSynthesis hook for reading analysis results aloud.
 */
export function useReadAloud() {
  const synth = typeof window !== "undefined" && "speechSynthesis" in window ? window.speechSynthesis : null;
  const supported = Boolean(synth);

  const [status, setStatus] = useState("idle"); // idle | speaking | paused
  const [error, setError] = useState("");

  useEffect(() => () => { synth?.cancel?.(); }, [synth]);

  const speak = useCallback((text, language = "en") => {
    if (!synth || typeof SpeechSynthesisUtterance === "undefined") {
      setError("Read aloud is not supported in this browser.");
      return;
    }
    if (!text?.trim()) return;
    setError("");
    synth.cancel();

    const utt = new SpeechSynthesisUtterance(text);
    const targetLang = SPEECH_LANG[language] ?? "en-IN";
    utt.lang = targetLang;
    const voices = synth.getVoices?.() ?? [];
    const match = voices.find((v) => v.lang?.toLowerCase().startsWith(language === "ta" ? "ta" : "en"));
    if (match) utt.voice = match;

    utt.onstart = () => setStatus("speaking");
    utt.onpause = () => setStatus("paused");
    utt.onresume = () => setStatus("speaking");
    utt.onend = () => setStatus("idle");
    utt.onerror = () => {
      setStatus("idle");
      setError("Unable to play voice summary on this device.");
    };

    setStatus("speaking");
    synth.speak(utt);
  }, [synth]);

  const pause = useCallback(() => {
    if (!synth) return;
    synth.pause();
    setStatus("paused");
  }, [synth]);

  const resume = useCallback(() => {
    if (!synth) return;
    synth.resume();
    setStatus("speaking");
  }, [synth]);

  const stop = useCallback(() => {
    synth?.cancel?.();
    setStatus("idle");
  }, [synth]);

  return { supported, status, error, speak, pause, resume, stop };
}
