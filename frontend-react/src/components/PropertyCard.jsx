import React from "react";

export default function PropertyCard({ property }) {
  const p = property;
  return (
    <div className="card">
      <div className="card-title">{p.title}</div>
      <div className="card-price mono">${Number(p.price).toLocaleString("en-US")}</div>
      <div className="card-meta">
        {p.bhk} · {p.sqft} sqft
      </div>
      <div className="card-location">
        {p.locality}, {p.city}
      </div>
      {p.pros?.length > 0 && (
        <div className="card-tags card-tags-pos">
          {p.pros.map((pro, i) => (
            <span key={i} className="tag tag-pos">
              {pro}
            </span>
          ))}
        </div>
      )}
      {p.cons?.length > 0 && (
        <div className="card-tags card-tags-neg">
          {p.cons.map((con, i) => (
            <span key={i} className="tag tag-neg">
              {con}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
