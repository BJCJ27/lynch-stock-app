import { useEffect, useRef } from "react";

export default function ErrorModal({ title, message, onClose }) {
  const okButton = useRef(null);

  // Focus the OK button when the pop-up opens, and close on Escape.
  useEffect(() => {
    okButton.current?.focus();
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="overlay" role="dialog" aria-modal="true" aria-labelledby="error-title">
      <div className="modal">
        <h3 id="error-title">{title}</h3>
        <p>{message}</p>
        <button ref={okButton} onClick={onClose}>
          OK
        </button>
      </div>
    </div>
  );
}
