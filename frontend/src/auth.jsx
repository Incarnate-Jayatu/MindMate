import { useEffect, useRef } from "react";

let gisPromise = null;
function loadGoogle() {
  if (window.google?.accounts?.id) return Promise.resolve();
  gisPromise ||= new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = "https://accounts.google.com/gsi/client";
    s.async = true;
    s.onload = resolve;
    s.onerror = () => { gisPromise = null; reject(new Error("Google script blocked")); };
    document.head.appendChild(s);
  });
  return gisPromise;
}

/** Google's own sign-in button. Renders nothing until the server says Google is set up. */
export function GoogleButton({ clientId, onCredential }) {
  const box = useRef(null);
  const latest = useRef(onCredential);
  latest.current = onCredential;

  useEffect(() => {
    if (!clientId) return undefined;
    let cancelled = false;
    loadGoogle().then(() => {
      if (cancelled || !box.current) return;
      window.google.accounts.id.initialize({ client_id: clientId, callback: (r) => latest.current(r.credential) });
      window.google.accounts.id.renderButton(box.current, { theme: "outline", size: "large", text: "continue_with", shape: "pill", width: 260 });
    }).catch(() => {});
    return () => { cancelled = true; };
  }, [clientId]);

  if (!clientId) return null;
  return <div ref={box} className="min-h-[44px]" />;
}

export function Avatar({ user, size = 36 }) {
  const style = { width: size, height: size };
  if (user.picture) {
    return <img src={user.picture} alt="" referrerPolicy="no-referrer" style={style} className="shrink-0 rounded-full border-2 border-ink object-cover" />;
  }
  return (
    <span style={{ ...style, fontSize: size * 0.45 }} aria-hidden="true"
      className="grid shrink-0 place-items-center rounded-full border-2 border-ink bg-marker font-display font-bold">
      {(user.name || "?").trim().charAt(0).toUpperCase()}
    </span>
  );
}
