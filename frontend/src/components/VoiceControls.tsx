import { Mic, MicOff, Pause, Play, Square } from "lucide-react";
import { useRef, useState } from "react";

export function SpeechInput({
  onTranscript,
}: {
  onTranscript: (text: string) => void;
}) {
  const [listening, setListening] = useState(false);
  const [error, setError] = useState("");
  const recognition = useRef<SpeechRecognition | null>(null);
  const Constructor =
    window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Constructor)
    return (
      <span className="text-xs text-slate-500">
        Voice input is unavailable in this browser.
      </span>
    );
  const start = () => {
    setError("");
    const instance = new Constructor();
    recognition.current = instance;
    instance.lang = "en-NG";
    instance.continuous = false;
    instance.interimResults = true;
    instance.onresult = (event) => {
      let text = "";
      for (let i = 0; i < event.results.length; i += 1)
        text += event.results[i][0].transcript;
      onTranscript(text.trim());
    };
    instance.onerror = (event) => {
      setError(
        event.error === "not-allowed"
          ? "Microphone permission was denied."
          : `Speech recognition failed: ${event.error}`,
      );
      setListening(false);
    };
    instance.onend = () => setListening(false);
    try {
      instance.start();
      setListening(true);
    } catch {
      setError("Could not start speech recognition.");
    }
  };
  const stop = () => {
    recognition.current?.stop();
    setListening(false);
  };
  return (
    <div className="flex flex-wrap items-center gap-2">
      <button
        type="button"
        className="button-secondary !min-h-10"
        aria-label={listening ? "Stop voice input" : "Start voice input"}
        onClick={listening ? stop : start}
      >
        {listening ? <MicOff size={17} /> : <Mic size={17} />}{" "}
        {listening ? "Stop" : "Dictate"}
      </button>
      {error && (
        <span role="alert" className="text-xs text-red-600">
          {error}
        </span>
      )}
    </div>
  );
}

export function SpeechOutput({ text }: { text: string }) {
  const supported = "speechSynthesis" in window;
  const [state, setState] = useState<"idle" | "playing" | "paused">("idle");
  if (!supported)
    return (
      <span className="text-xs text-slate-500">
        Speech playback unavailable.
      </span>
    );
  const play = () => {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-NG";
    utterance.onend = () => setState("idle");
    utterance.onerror = () => setState("idle");
    window.speechSynthesis.speak(utterance);
    setState("playing");
  };
  const pause = () => {
    if (state === "playing") {
      window.speechSynthesis.pause();
      setState("paused");
    } else {
      window.speechSynthesis.resume();
      setState("playing");
    }
  };
  const stop = () => {
    window.speechSynthesis.cancel();
    setState("idle");
  };
  return (
    <div className="flex gap-1">
      <button
        className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-slate-800"
        aria-label="Play answer"
        onClick={play}
      >
        <Play size={16} />
      </button>
      {state !== "idle" && (
        <>
          <button
            className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-slate-800"
            aria-label={state === "paused" ? "Resume answer" : "Pause answer"}
            onClick={pause}
          >
            {state === "paused" ? <Play size={16} /> : <Pause size={16} />}
          </button>
          <button
            className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-slate-800"
            aria-label="Stop answer"
            onClick={stop}
          >
            <Square size={15} />
          </button>
        </>
      )}
    </div>
  );
}
