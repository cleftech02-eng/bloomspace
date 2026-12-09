import { useEffect, useRef } from "react";

const CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID;

// Shows Google's own sign-in button. Google hands us a signed token (the "credential").
// We never trust it in the browser: we send it to the API, which checks it with Google.
export default function GoogleButton({ onToken }) {
  const box = useRef(null);
  useEffect(() => {
    if (!CLIENT_ID) return;
    const start = () => {
      window.google.accounts.id.initialize({
        client_id: CLIENT_ID,
        callback: (response) => onToken(response.credential),
      });
      window.google.accounts.id.renderButton(box.current, { theme: "outline", size: "large" });
    };
    if (window.google?.accounts) return start();
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    script.onload = start;
    document.body.appendChild(script);
  }, []);
  if (!CLIENT_ID) return <p>Google sign-up is off. Add VITE_GOOGLE_CLIENT_ID to your .env file.</p>;
  return <div ref={box} />;
}
