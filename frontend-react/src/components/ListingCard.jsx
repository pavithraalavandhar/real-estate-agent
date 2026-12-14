import React from "react";
import { HeartIcon, BedIcon, BathIcon, ExpandIcon, PinIcon } from "./EmIcons.jsx";

export default function ListingCard({ listing }) {
  const l = listing;
  return (
    <div className="em-card">
      <div className="em-card-media">
        <img src={l.image} alt={l.title} loading="lazy" />
        {l.furnished && <span className="em-card-badge">Furnished</span>}
        <button className="em-card-heart" aria-label="Save listing" type="button">
          <HeartIcon size={16} />
        </button>
        <div className="em-card-price">
          <span className="amount">₹{l.price.toLocaleString("en-IN")}</span>
          <span className="per">/month</span>
        </div>
      </div>
      <div className="em-card-body">
        <div className="em-card-title">{l.title}</div>
        <div className="em-card-loc">
          <PinIcon size={14} />
          {l.location}, {l.city}
        </div>
        <div className="em-card-meta">
          <span>
            <BedIcon size={14} /> {l.beds}
          </span>
          <span>
            <BathIcon size={14} /> {l.baths}
          </span>
          <span>
            <ExpandIcon size={14} /> {l.sqft.toLocaleString("en-IN")} sqft
          </span>
        </div>
      </div>
    </div>
  );
}
