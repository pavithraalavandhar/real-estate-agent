import React from "react";
import { PinGlyph } from "./Icons.jsx";
import PropertyCard from "./PropertyCard.jsx";
import RentalCard from "./RentalCard.jsx";
import MapView from "./MapView.jsx";

export default function MessageBubble({ message }) {
  const isUser = message.role === "user";

  return (
    <div className={`msg-row ${isUser ? "msg-row-user" : "msg-row-assistant"}`}>
      {!isUser && (
        <div className="msg-avatar">
          <PinGlyph size={16} color="var(--paper)" />
        </div>
      )}
      <div className={`msg-bubble ${isUser ? "msg-bubble-user" : "msg-bubble-assistant"}`}>
        <div className="msg-text">{message.content}</div>

        {message.properties?.length > 0 && (
          <div className="card-grid">
            {message.properties.map((p, i) => (
              <PropertyCard key={i} property={p} />
            ))}
          </div>
        )}

        {message.rental_listings?.length > 0 && (
          <>
            <div className="section-label section-label-inline">Rental listings found</div>
            <div className="card-grid">
              {message.rental_listings.map((r, i) => (
                <RentalCard key={i} listing={r} />
              ))}
            </div>
          </>
        )}

        {message.map_data && <MapView mapData={message.map_data} />}
      </div>
    </div>
  );
}
