import React from "react";

export function PinGlyph({ size = 20, color = "currentColor" }) {
  // Signature mark: a location pin with a keyhole cut-out — ties the
  // "find a place" (geocoding/map) and "find a key" (rental) ideas together.
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 22s7-7.58 7-13a7 7 0 1 0-14 0c0 5.42 7 13 7 13Z"
        fill={color}
      />
      <circle cx="12" cy="9" r="1.6" fill="var(--paper)" />
      <rect x="11.3" y="9.6" width="1.4" height="3.2" rx="0.5" fill="var(--paper)" />
    </svg>
  );
}

export function KeyGlyph({ size = 16, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="7" cy="14" r="4" stroke={color} strokeWidth="2" />
      <path d="M10 11l9-9M17 4l2.5 2.5M14 7l2 2" stroke={color} strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}

export function HomeGlyph({ size = 16, color = "currentColor" }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M3 11l9-7 9 7" stroke={color} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M5 10v9a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1v-9" stroke={color} strokeWidth="2" strokeLinejoin="round" />
    </svg>
  );
}
