import { useEffect, useRef, useState } from "react";

export default function useVoice({ setNotice, setInput, inputRef }) {
  const [listening, setListening] = useState(false);
  const recognitionRef = useRef(null);

  function stopAll() {
    window.speechSynthesis?.cancel();
    recognitionRef.current?.stop();
  }

  function stopSpeaking() {
    window.speechSynthesis?.cancel();
  }

  // Stop voice services on unmount
  useEffect(() => {
    return () => {
      recognitionRef.current?.stop();
      window.speechSynthesis?.cancel();
    };
  }, []);

  function toggleVoice() {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
      setNotice("Voice input is not supported in this browser. Try Chrome or Edge.");
      return;
    }

    if (listening) {
      recognitionRef.current?.stop();
      setListening(false);
      return;
    }

    const recognition = new SpeechRecognition();

    recognition.lang = "en-IN";
    recognition.interimResults = false;
    recognition.continuous = false;

    recognitionRef.current = recognition;

    recognition.onstart = () => {
      setListening(true);
      setNotice("Listening… speak now.");
    };

    recognition.onresult = (event) => {
      setInput(event.results[0][0].transcript);
      setNotice("Voice captured. Press send when ready.");
      inputRef.current?.focus();
    };

    recognition.onerror = (event) => {
      setNotice(`Voice input error: ${event.error}`);
      setListening(false);
    };

    recognition.onend = () => setListening(false);

    recognition.start();
  }

  function speak(text) {
    if (!window.speechSynthesis) {
      setNotice("Text-to-speech is not supported in this browser.");
      return;
    }

    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-IN";

    window.speechSynthesis.speak(utterance);
  }

  return { listening, toggleVoice, speak, stopAll, stopSpeaking };
}
