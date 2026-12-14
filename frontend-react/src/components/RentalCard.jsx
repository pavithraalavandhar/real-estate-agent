import React from "react";
import { KeyGlyph } from "./Icons.jsx";

const SOURCE_LABELS = {
  "99acres_apify": "99acres",
  "magicbricks_apify": "MagicBricks",
  "nobroker_apify": "NoBroker",
  "housing_apify": "Housing.com",
  mock_fallback_india: "Sample data",
  mock_fallback: "Sample data",
  craigslist_rss: "Craigslist",
};

function currencyFor(source = "") {
  return source.includes("india") || source.endsWith("_apify") ? "₹" : "$";
}

export default function RentalCard({ listing }) {
  const r = listing;
  const isFallback = r.source === "mock_fallback_india" || r.source === "mock_fallback";
  const currency = currencyFor(r.source);
  const sourceLabel = SOURCE_LABELS[r.source] || r.source;

  return (
    <div className={`card card-rental ${isFallback ? "card-fallback" : ""}`}>
      <div className="card-title">{r.title}</div>
      <div className="card-price mono">
        {r.price ? `${currency}${Number(r.price).toLocaleString("en-IN")}/mo` : "Price not listed"}
      </div>
      <div className="card-meta">
        {r.bhk}
        {r.sqft ? ` · ${r.sqft} sqft` : ""}
      </div>
      <div className="card-location">{r.location_text || "Location not specified"}</div>

      {r.geocode_approximate && (
        <div className="card-note">📌 Map pin is approximate — exact address not published</div>
      )}

      <div className="card-footer">
        <span className={`source-badge ${isFallback ? "source-badge-fallback" : ""}`}>
          <KeyGlyph size={12} color={isFallback ? "var(--charcoal-soft)" : "var(--teal)"} />
          {isFallback ? "Sample data" : `Live · ${sourceLabel}`}
        </span>
        {r.url && (
          <a className="btn btn-link" href={r.url} target="_blank" rel="noreferrer">
            View listing →
          </a>
        )}
      </div>
    </div>
  );
}
